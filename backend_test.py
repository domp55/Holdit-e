import requests
import sys
import json
import tempfile
import os
from datetime import datetime

class HolditAPITester:
    def __init__(self, base_url="https://file-pwd-manager.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details
        })

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)
        
        if files:
            # Remove Content-Type for file uploads
            test_headers.pop('Content-Type', None)

        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        print(f"   Method: {method}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers)
            elif method == 'POST':
                if files:
                    response = requests.post(url, files=files, headers=test_headers)
                else:
                    response = requests.post(url, json=data, headers=test_headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            
            if success:
                self.log_test(name, True)
                try:
                    return True, response.json() if response.content else {}
                except:
                    return True, {}
            else:
                error_msg = f"Expected {expected_status}, got {response.status_code}"
                try:
                    error_detail = response.json()
                    error_msg += f" - {error_detail}"
                except:
                    error_msg += f" - {response.text}"
                self.log_test(name, False, error_msg)
                return False, {}

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_user_registration(self):
        """Test user registration"""
        test_email = f"test_user_{datetime.now().strftime('%H%M%S')}@holdit.com"
        test_password = "TestPassword123!"
        
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data={"email": test_email, "password": test_password}
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.user_id = response['user']['id']
            self.test_email = test_email
            self.test_password = test_password
            return True
        return False

    def test_user_login(self):
        """Test user login with registered credentials"""
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data={"email": self.test_email, "password": self.test_password}
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            return True
        return False

    def test_get_user_profile(self):
        """Test getting current user profile"""
        success, response = self.run_test(
            "Get User Profile",
            "GET",
            "auth/me",
            200
        )
        return success and 'email' in response

    def test_create_password(self):
        """Test creating a new password entry"""
        password_data = {
            "title": "Test Gmail Account",
            "username": "testuser@gmail.com",
            "password": "SuperSecretPassword123!",
            "url": "https://gmail.com",
            "notes": "My test Gmail account"
        }
        
        success, response = self.run_test(
            "Create Password Entry",
            "POST",
            "passwords",
            200,
            data=password_data
        )
        
        if success and 'id' in response:
            self.password_id = response['id']
            return True
        return False

    def test_list_passwords(self):
        """Test listing user passwords"""
        success, response = self.run_test(
            "List Passwords",
            "GET",
            "passwords",
            200
        )
        
        return success and isinstance(response, list)

    def test_decrypt_password(self):
        """Test decrypting a password"""
        if not hasattr(self, 'password_id'):
            self.log_test("Decrypt Password", False, "No password ID available")
            return False
            
        success, response = self.run_test(
            "Decrypt Password",
            "GET",
            f"passwords/{self.password_id}/decrypt",
            200
        )
        
        return success and 'password' in response and response['password'] == "SuperSecretPassword123!"

    def test_update_password(self):
        """Test updating a password entry"""
        if not hasattr(self, 'password_id'):
            self.log_test("Update Password", False, "No password ID available")
            return False
            
        update_data = {
            "title": "Updated Gmail Account",
            "notes": "Updated notes for my Gmail account"
        }
        
        success, response = self.run_test(
            "Update Password Entry",
            "PUT",
            f"passwords/{self.password_id}",
            200,
            data=update_data
        )
        
        return success and response.get('title') == "Updated Gmail Account"

    def test_file_upload(self):
        """Test file upload"""
        # Create a temporary test file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("This is a test file for Holdit file manager.\nTesting upload functionality.")
            temp_file_path = f.name
        
        try:
            with open(temp_file_path, 'rb') as f:
                files = {'file': ('test_document.txt', f, 'text/plain')}
                
                success, response = self.run_test(
                    "File Upload",
                    "POST",
                    "files/upload",
                    200,
                    files=files
                )
                
                if success and 'id' in response:
                    self.file_id = response['id']
                    return True
                return False
        finally:
            os.unlink(temp_file_path)

    def test_list_files(self):
        """Test listing user files"""
        success, response = self.run_test(
            "List Files",
            "GET",
            "files",
            200
        )
        
        return success and isinstance(response, list)

    def test_download_file(self):
        """Test file download"""
        if not hasattr(self, 'file_id'):
            self.log_test("Download File", False, "No file ID available")
            return False
            
        url = f"{self.api_url}/files/{self.file_id}/download"
        headers = {'Authorization': f'Bearer {self.token}'}
        
        print(f"\n🔍 Testing Download File...")
        print(f"   URL: {url}")
        
        try:
            response = requests.get(url, headers=headers)
            success = response.status_code == 200 and len(response.content) > 0
            
            if success:
                self.log_test("Download File", True)
                return True
            else:
                self.log_test("Download File", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Download File", False, f"Exception: {str(e)}")
            return False

    def test_delete_password(self):
        """Test deleting a password entry"""
        if not hasattr(self, 'password_id'):
            self.log_test("Delete Password", False, "No password ID available")
            return False
            
        success, response = self.run_test(
            "Delete Password Entry",
            "DELETE",
            f"passwords/{self.password_id}",
            200
        )
        
        return success

    def test_delete_file(self):
        """Test deleting a file"""
        if not hasattr(self, 'file_id'):
            self.log_test("Delete File", False, "No file ID available")
            return False
            
        success, response = self.run_test(
            "Delete File",
            "DELETE",
            f"files/{self.file_id}",
            200
        )
        
        return success

    def test_invalid_login(self):
        """Test login with invalid credentials"""
        success, response = self.run_test(
            "Invalid Login (should fail)",
            "POST",
            "auth/login",
            401,
            data={"email": "invalid@email.com", "password": "wrongpassword"}
        )
        
        return success  # Success means we got the expected 401

    def test_unauthorized_access(self):
        """Test accessing protected endpoint without token"""
        # Temporarily remove token
        original_token = self.token
        self.token = None
        
        success, response = self.run_test(
            "Unauthorized Access (should fail)",
            "GET",
            "passwords",
            401
        )
        
        # Restore token
        self.token = original_token
        return success  # Success means we got the expected 401

def main():
    print("🚀 Starting Holdit API Testing...")
    print("=" * 50)
    
    tester = HolditAPITester()
    
    # Test sequence
    test_sequence = [
        # Authentication tests
        tester.test_user_registration,
        tester.test_user_login,
        tester.test_get_user_profile,
        
        # Password management tests
        tester.test_create_password,
        tester.test_list_passwords,
        tester.test_decrypt_password,
        tester.test_update_password,
        
        # File management tests
        tester.test_file_upload,
        tester.test_list_files,
        tester.test_download_file,
        
        # Cleanup tests
        tester.test_delete_password,
        tester.test_delete_file,
        
        # Security tests
        tester.test_invalid_login,
        tester.test_unauthorized_access,
    ]
    
    # Run all tests
    for test_func in test_sequence:
        try:
            test_func()
        except Exception as e:
            print(f"❌ {test_func.__name__} - Exception: {str(e)}")
            tester.tests_run += 1
    
    # Print summary
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed. Check the details above.")
        
        # Print failed tests
        failed_tests = [result for result in tester.test_results if not result['success']]
        if failed_tests:
            print("\n❌ Failed Tests:")
            for test in failed_tests:
                print(f"   - {test['test']}: {test['details']}")
        
        return 1

if __name__ == "__main__":
    sys.exit(main())