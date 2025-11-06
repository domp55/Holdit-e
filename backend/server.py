from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, UploadFile, File as FastAPIFile
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import FileResponse as FastAPIFileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
import jwt
from cryptography.fernet import Fernet
import base64
import hashlib
import shutil

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Encryption for passwords
ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY', Fernet.generate_key().decode())
cipher_suite = Fernet(ENCRYPTION_KEY.encode() if isinstance(ENCRYPTION_KEY, str) else ENCRYPTION_KEY)

# Upload directory
UPLOAD_DIR = ROOT_DIR / 'uploads'
UPLOAD_DIR.mkdir(exist_ok=True)

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: User

class Password(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    username: Optional[str] = None
    password: str  # encrypted
    url: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PasswordCreate(BaseModel):
    title: str
    username: Optional[str] = None
    password: str
    url: Optional[str] = None
    notes: Optional[str] = None

class PasswordUpdate(BaseModel):
    title: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    url: Optional[str] = None
    notes: Optional[str] = None

class PasswordResponse(BaseModel):
    id: str
    title: str
    username: Optional[str] = None
    url: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class PasswordDecrypted(BaseModel):
    password: str

class FileModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    filename: str
    original_filename: str
    size: int
    mime_type: Optional[str] = None
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class FileResponse(BaseModel):
    id: str
    filename: str
    size: int
    mime_type: Optional[str] = None
    uploaded_at: datetime

# Helper functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def encrypt_password(password: str) -> str:
    return cipher_suite.encrypt(password.encode()).decode()

def decrypt_password(encrypted_password: str) -> str:
    return cipher_suite.decrypt(encrypted_password.encode()).decode()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    
    user_doc = await db.users.find_one({"id": user_id}, {"_id": 0})
    if user_doc is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    
    if isinstance(user_doc['created_at'], str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    
    return User(**user_doc)

# Auth routes
@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    
    # Create user
    user = User(email=user_data.email)
    user_dict = user.model_dump()
    user_dict['password'] = hash_password(user_data.password)
    user_dict['created_at'] = user_dict['created_at'].isoformat()
    
    await db.users.insert_one(user_dict)
    
    # Create token
    access_token = create_access_token(data={"sub": user.id})
    
    return Token(access_token=access_token, token_type="bearer", user=user)

@api_router.post("/auth/login", response_model=Token)
async def login(user_data: UserLogin):
    # Find user
    user_doc = await db.users.find_one({"email": user_data.email})
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    
    # Verify password
    if not verify_password(user_data.password, user_doc['password']):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    
    # Create token
    if isinstance(user_doc['created_at'], str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    
    user = User(**{k: v for k, v in user_doc.items() if k != 'password'})
    access_token = create_access_token(data={"sub": user.id})
    
    return Token(access_token=access_token, token_type="bearer", user=user)

@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

# Password routes
@api_router.get("/passwords", response_model=List[PasswordResponse])
async def get_passwords(current_user: User = Depends(get_current_user)):
    passwords = await db.passwords.find({"user_id": current_user.id}, {"_id": 0}).to_list(1000)
    
    response = []
    for pwd in passwords:
        if isinstance(pwd['created_at'], str):
            pwd['created_at'] = datetime.fromisoformat(pwd['created_at'])
        if isinstance(pwd['updated_at'], str):
            pwd['updated_at'] = datetime.fromisoformat(pwd['updated_at'])
        
        response.append(PasswordResponse(
            id=pwd['id'],
            title=pwd['title'],
            username=pwd.get('username'),
            url=pwd.get('url'),
            notes=pwd.get('notes'),
            created_at=pwd['created_at'],
            updated_at=pwd['updated_at']
        ))
    
    return response

@api_router.post("/passwords", response_model=PasswordResponse)
async def create_password(pwd_data: PasswordCreate, current_user: User = Depends(get_current_user)):
    encrypted_pwd = encrypt_password(pwd_data.password)
    
    password = Password(
        user_id=current_user.id,
        title=pwd_data.title,
        username=pwd_data.username,
        password=encrypted_pwd,
        url=pwd_data.url,
        notes=pwd_data.notes
    )
    
    pwd_dict = password.model_dump()
    pwd_dict['created_at'] = pwd_dict['created_at'].isoformat()
    pwd_dict['updated_at'] = pwd_dict['updated_at'].isoformat()
    
    await db.passwords.insert_one(pwd_dict)
    
    return PasswordResponse(
        id=password.id,
        title=password.title,
        username=password.username,
        url=password.url,
        notes=password.notes,
        created_at=password.created_at,
        updated_at=password.updated_at
    )

@api_router.get("/passwords/{password_id}/decrypt", response_model=PasswordDecrypted)
async def decrypt_password_endpoint(password_id: str, current_user: User = Depends(get_current_user)):
    pwd_doc = await db.passwords.find_one({"id": password_id, "user_id": current_user.id}, {"_id": 0})
    if not pwd_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Password not found")
    
    decrypted = decrypt_password(pwd_doc['password'])
    return PasswordDecrypted(password=decrypted)

@api_router.put("/passwords/{password_id}", response_model=PasswordResponse)
async def update_password(password_id: str, pwd_data: PasswordUpdate, current_user: User = Depends(get_current_user)):
    pwd_doc = await db.passwords.find_one({"id": password_id, "user_id": current_user.id}, {"_id": 0})
    if not pwd_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Password not found")
    
    update_data = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    if pwd_data.title is not None:
        update_data['title'] = pwd_data.title
    if pwd_data.username is not None:
        update_data['username'] = pwd_data.username
    if pwd_data.password is not None:
        update_data['password'] = encrypt_password(pwd_data.password)
    if pwd_data.url is not None:
        update_data['url'] = pwd_data.url
    if pwd_data.notes is not None:
        update_data['notes'] = pwd_data.notes
    
    await db.passwords.update_one({"id": password_id}, {"$set": update_data})
    
    updated_doc = await db.passwords.find_one({"id": password_id}, {"_id": 0})
    
    if isinstance(updated_doc['created_at'], str):
        updated_doc['created_at'] = datetime.fromisoformat(updated_doc['created_at'])
    if isinstance(updated_doc['updated_at'], str):
        updated_doc['updated_at'] = datetime.fromisoformat(updated_doc['updated_at'])
    
    return PasswordResponse(
        id=updated_doc['id'],
        title=updated_doc['title'],
        username=updated_doc.get('username'),
        url=updated_doc.get('url'),
        notes=updated_doc.get('notes'),
        created_at=updated_doc['created_at'],
        updated_at=updated_doc['updated_at']
    )

@api_router.delete("/passwords/{password_id}")
async def delete_password(password_id: str, current_user: User = Depends(get_current_user)):
    result = await db.passwords.delete_one({"id": password_id, "user_id": current_user.id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Password not found")
    
    return {"message": "Password deleted successfully"}

# File routes
@api_router.post("/files/upload", response_model=FileResponse)
async def upload_file(file: UploadFile = FastAPIFile(...), current_user: User = Depends(get_current_user)):
    # Generate unique filename
    file_id = str(uuid.uuid4())
    file_extension = Path(file.filename).suffix
    unique_filename = f"{file_id}{file_extension}"
    file_path = UPLOAD_DIR / current_user.id / unique_filename
    
    # Create user directory if it doesn't exist
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Get file size
    file_size = file_path.stat().st_size
    
    # Create file record
    file_model = FileModel(
        user_id=current_user.id,
        filename=unique_filename,
        original_filename=file.filename,
        size=file_size,
        mime_type=file.content_type
    )
    
    file_dict = file_model.model_dump()
    file_dict['uploaded_at'] = file_dict['uploaded_at'].isoformat()
    
    await db.files.insert_one(file_dict)
    
    return FileResponse(
        id=file_model.id,
        filename=file_model.original_filename,
        size=file_model.size,
        mime_type=file_model.mime_type,
        uploaded_at=file_model.uploaded_at
    )

@api_router.get("/files", response_model=List[FileResponse])
async def get_files(current_user: User = Depends(get_current_user)):
    files = await db.files.find({"user_id": current_user.id}, {"_id": 0}).to_list(1000)
    
    response = []
    for file in files:
        if isinstance(file['uploaded_at'], str):
            file['uploaded_at'] = datetime.fromisoformat(file['uploaded_at'])
        
        response.append(FileResponse(
            id=file['id'],
            filename=file['original_filename'],
            size=file['size'],
            mime_type=file.get('mime_type'),
            uploaded_at=file['uploaded_at']
        ))
    
    return response

@api_router.get("/files/{file_id}/download")
async def download_file(file_id: str, current_user: User = Depends(get_current_user)):
    file_doc = await db.files.find_one({"id": file_id, "user_id": current_user.id}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    
    file_path = UPLOAD_DIR / current_user.id / file_doc['filename']
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on disk")
    
    return FastAPIFileResponse(
        path=file_path,
        filename=file_doc['original_filename'],
        media_type=file_doc.get('mime_type', 'application/octet-stream')
    )

@api_router.delete("/files/{file_id}")
async def delete_file(file_id: str, current_user: User = Depends(get_current_user)):
    file_doc = await db.files.find_one({"id": file_id, "user_id": current_user.id}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    
    # Delete file from disk
    file_path = UPLOAD_DIR / current_user.id / file_doc['filename']
    if file_path.exists():
        file_path.unlink()
    
    # Delete record from database
    await db.files.delete_one({"id": file_id})
    
    return {"message": "File deleted successfully"}

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
