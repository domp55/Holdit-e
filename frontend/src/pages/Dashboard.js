import { useContext } from 'react';
import { Routes, Route, Link, useLocation, Navigate } from 'react-router-dom';
import { AuthContext } from '@/App';
import { Button } from '@/components/ui/button';
import { Shield, Lock, FileText, LogOut } from 'lucide-react';
import PasswordManager from '@/components/PasswordManager';
import FileManager from '@/components/FileManager';

const Dashboard = () => {
  const { user, logout } = useContext(AuthContext);
  const location = useLocation();

  const isActive = (path) => location.pathname === path;

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-blue-100">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-md border-b border-blue-100 sticky top-0 z-50 shadow-sm">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="bg-gradient-to-br from-blue-500 to-blue-700 p-2 rounded-xl">
                <Shield className="w-6 h-6 text-white" />
              </div>
              <h1 className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-blue-800 bg-clip-text text-transparent" style={{ fontFamily: 'Space Grotesk, sans-serif' }}>
                Holdit
              </h1>
            </div>
            <div className="flex items-center gap-4">
              <span className="text-sm text-gray-600" style={{ fontFamily: 'Inter, sans-serif' }}>{user?.email}</span>
              <Button 
                onClick={logout} 
                variant="outline" 
                size="sm"
                className="border-blue-200 hover:bg-blue-50"
                data-testid="logout-button"
              >
                <LogOut className="w-4 h-4 mr-2" />
                Salir
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Navigation */}
      <div className="container mx-auto px-4 py-6">
        <div className="flex gap-4 mb-8">
          <Link to="/dashboard/passwords">
            <Button
              variant={isActive('/dashboard/passwords') ? 'default' : 'outline'}
              className={isActive('/dashboard/passwords') 
                ? 'bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800' 
                : 'border-blue-200 hover:bg-blue-50'}
              data-testid="nav-passwords-button"
            >
              <Lock className="w-4 h-4 mr-2" />
              Contraseñas
            </Button>
          </Link>
          <Link to="/dashboard/files">
            <Button
              variant={isActive('/dashboard/files') ? 'default' : 'outline'}
              className={isActive('/dashboard/files') 
                ? 'bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800' 
                : 'border-blue-200 hover:bg-blue-50'}
              data-testid="nav-files-button"
            >
              <FileText className="w-4 h-4 mr-2" />
              Archivos
            </Button>
          </Link>
        </div>

        {/* Content */}
        <Routes>
          <Route index element={<Navigate to="/dashboard/passwords" />} />
          <Route path="passwords" element={<PasswordManager />} />
          <Route path="files" element={<FileManager />} />
        </Routes>
      </div>
    </div>
  );
};

export default Dashboard;
