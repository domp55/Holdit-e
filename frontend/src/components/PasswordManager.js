import { useState, useEffect } from 'react';
import axios from 'axios';
import { API } from '@/App';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger } from '@/components/ui/alert-dialog';
import { toast } from 'sonner';
import { Plus, Eye, EyeOff, Copy, Edit, Trash2, Globe } from 'lucide-react';

const PasswordManager = () => {
  const [passwords, setPasswords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showPassword, setShowPassword] = useState({});
  const [decryptedPasswords, setDecryptedPasswords] = useState({});
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [currentPassword, setCurrentPassword] = useState(null);
  const [formData, setFormData] = useState({
    title: '',
    username: '',
    password: '',
    url: '',
    notes: ''
  });

  useEffect(() => {
    fetchPasswords();
  }, []);

  const fetchPasswords = async () => {
    try {
      const response = await axios.get(`${API}/passwords`);
      setPasswords(response.data);
    } catch (error) {
      toast.error('Error al cargar las contraseñas');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/passwords`, formData);
      toast.success('Contraseña creada exitosamente');
      setIsCreateOpen(false);
      setFormData({ title: '', username: '', password: '', url: '', notes: '' });
      fetchPasswords();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error al crear la contraseña');
    }
  };

  const handleEdit = async (e) => {
    e.preventDefault();
    try {
      await axios.put(`${API}/passwords/${currentPassword.id}`, formData);
      toast.success('Contraseña actualizada exitosamente');
      setIsEditOpen(false);
      setCurrentPassword(null);
      setFormData({ title: '', username: '', password: '', url: '', notes: '' });
      fetchPasswords();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error al actualizar la contraseña');
    }
  };

  const handleDelete = async (id) => {
    try {
      await axios.delete(`${API}/passwords/${id}`);
      toast.success('Contraseña eliminada exitosamente');
      fetchPasswords();
    } catch (error) {
      toast.error('Error al eliminar la contraseña');
    }
  };

  const toggleShowPassword = async (id) => {
    if (showPassword[id]) {
      setShowPassword({ ...showPassword, [id]: false });
    } else {
      if (!decryptedPasswords[id]) {
        try {
          const response = await axios.get(`${API}/passwords/${id}/decrypt`);
          setDecryptedPasswords({ ...decryptedPasswords, [id]: response.data.password });
        } catch (error) {
          toast.error('Error al desencriptar la contraseña');
          return;
        }
      }
      setShowPassword({ ...showPassword, [id]: true });
    }
  };

  const copyToClipboard = async (id) => {
    try {
      let password = decryptedPasswords[id];
      if (!password) {
        const response = await axios.get(`${API}/passwords/${id}/decrypt`);
        password = response.data.password;
        setDecryptedPasswords({ ...decryptedPasswords, [id]: password });
      }
      await navigator.clipboard.writeText(password);
      toast.success('Contraseña copiada al portapapeles');
    } catch (error) {
      toast.error('Error al copiar la contraseña');
    }
  };

  const openEditDialog = (pwd) => {
    setCurrentPassword(pwd);
    setFormData({
      title: pwd.title,
      username: pwd.username || '',
      password: '',
      url: pwd.url || '',
      notes: pwd.notes || ''
    });
    setIsEditOpen(true);
  };

  if (loading) {
    return <div className="text-center py-12">Cargando...</div>;
  }

  return (
    <div data-testid="password-manager">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h2 className="text-3xl font-bold text-blue-900" style={{ fontFamily: 'Space Grotesk, sans-serif' }}>Contraseñas</h2>
          <p className="text-gray-600 mt-1" style={{ fontFamily: 'Inter, sans-serif' }}>Gestiona tus contraseñas de forma segura</p>
        </div>
        <Dialog open={isCreateOpen} onOpenChange={setIsCreateOpen}>
          <DialogTrigger asChild>
            <Button className="bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800" data-testid="create-password-button">
              <Plus className="w-4 h-4 mr-2" />
              Nueva Contraseña
            </Button>
          </DialogTrigger>
          <DialogContent data-testid="create-password-dialog">
            <DialogHeader>
              <DialogTitle style={{ fontFamily: 'Space Grotesk, sans-serif' }}>Nueva Contraseña</DialogTitle>
              <DialogDescription>Agrega una nueva contraseña a tu gestor</DialogDescription>
            </DialogHeader>
            <form onSubmit={handleCreate}>
              <div className="space-y-4 py-4">
                <div>
                  <Label htmlFor="create-title">Título *</Label>
                  <Input
                    id="create-title"
                    data-testid="create-title-input"
                    placeholder="Ej: Gmail, Facebook, etc."
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    required
                  />
                </div>
                <div>
                  <Label htmlFor="create-username">Usuario / Email</Label>
                  <Input
                    id="create-username"
                    data-testid="create-username-input"
                    placeholder="usuario@ejemplo.com"
                    value={formData.username}
                    onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                  />
                </div>
                <div>
                  <Label htmlFor="create-password">Contraseña *</Label>
                  <Input
                    id="create-password"
                    data-testid="create-password-input"
                    type="password"
                    placeholder="••••••••"
                    value={formData.password}
                    onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                    required
                  />
                </div>
                <div>
                  <Label htmlFor="create-url">URL</Label>
                  <Input
                    id="create-url"
                    data-testid="create-url-input"
                    placeholder="https://ejemplo.com"
                    value={formData.url}
                    onChange={(e) => setFormData({ ...formData, url: e.target.value })}
                  />
                </div>
                <div>
                  <Label htmlFor="create-notes">Notas</Label>
                  <Textarea
                    id="create-notes"
                    data-testid="create-notes-input"
                    placeholder="Notas adicionales..."
                    value={formData.notes}
                    onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                  />
                </div>
              </div>
              <DialogFooter>
                <Button type="submit" data-testid="create-password-submit">Guardar</Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {passwords.length === 0 ? (
        <Card className="text-center py-12 border-blue-100">
          <CardContent>
            <p className="text-gray-500 mb-4" style={{ fontFamily: 'Inter, sans-serif' }}>No tienes contraseñas guardadas</p>
            <Button onClick={() => setIsCreateOpen(true)} className="bg-gradient-to-r from-blue-600 to-blue-700">
              <Plus className="w-4 h-4 mr-2" />
              Crear tu primera contraseña
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {passwords.map((pwd) => (
            <Card key={pwd.id} className="hover:shadow-lg transition-shadow border-blue-100" data-testid={`password-card-${pwd.id}`}>
              <CardHeader>
                <div className="flex justify-between items-start">
                  <div className="flex-1">
                    <CardTitle className="text-xl mb-2" style={{ fontFamily: 'Space Grotesk, sans-serif' }}>
                      {pwd.title}
                    </CardTitle>
                    <CardDescription>
                      {pwd.username && <div className="mb-1">Usuario: {pwd.username}</div>}
                      {pwd.url && (
                        <div className="flex items-center gap-2 text-blue-600">
                          <Globe className="w-3 h-3" />
                          <a href={pwd.url} target="_blank" rel="noopener noreferrer" className="hover:underline">
                            {pwd.url}
                          </a>
                        </div>
                      )}
                    </CardDescription>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      size="icon"
                      variant="outline"
                      onClick={() => toggleShowPassword(pwd.id)}
                      className="border-blue-200 hover:bg-blue-50"
                      data-testid={`toggle-password-${pwd.id}`}
                    >
                      {showPassword[pwd.id] ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </Button>
                    <Button
                      size="icon"
                      variant="outline"
                      onClick={() => copyToClipboard(pwd.id)}
                      className="border-blue-200 hover:bg-blue-50"
                      data-testid={`copy-password-${pwd.id}`}
                    >
                      <Copy className="w-4 h-4" />
                    </Button>
                    <Button
                      size="icon"
                      variant="outline"
                      onClick={() => openEditDialog(pwd)}
                      className="border-blue-200 hover:bg-blue-50"
                      data-testid={`edit-password-${pwd.id}`}
                    >
                      <Edit className="w-4 h-4" />
                    </Button>
                    <AlertDialog>
                      <AlertDialogTrigger asChild>
                        <Button
                          size="icon"
                          variant="outline"
                          className="border-red-200 hover:bg-red-50 text-red-600"
                          data-testid={`delete-password-${pwd.id}`}
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </AlertDialogTrigger>
                      <AlertDialogContent>
                        <AlertDialogHeader>
                          <AlertDialogTitle>¿Estás seguro?</AlertDialogTitle>
                          <AlertDialogDescription>
                            Esta acción no se puede deshacer. Se eliminará permanentemente la contraseña.
                          </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                          <AlertDialogCancel>Cancelar</AlertDialogCancel>
                          <AlertDialogAction onClick={() => handleDelete(pwd.id)} className="bg-red-600 hover:bg-red-700">
                            Eliminar
                          </AlertDialogAction>
                        </AlertDialogFooter>
                      </AlertDialogContent>
                    </AlertDialog>
                  </div>
                </div>
              </CardHeader>
              {(showPassword[pwd.id] || pwd.notes) && (
                <CardContent>
                  {showPassword[pwd.id] && (
                    <div className="mb-3 p-3 bg-blue-50 rounded-lg">
                      <Label className="text-xs text-gray-600">Contraseña:</Label>
                      <div className="font-mono text-sm mt-1" data-testid={`decrypted-password-${pwd.id}`}>
                        {decryptedPasswords[pwd.id]}
                      </div>
                    </div>
                  )}
                  {pwd.notes && (
                    <div>
                      <Label className="text-xs text-gray-600">Notas:</Label>
                      <p className="text-sm mt-1 text-gray-700">{pwd.notes}</p>
                    </div>
                  )}
                </CardContent>
              )}
            </Card>
          ))}
        </div>
      )}

      {/* Edit Dialog */}
      <Dialog open={isEditOpen} onOpenChange={setIsEditOpen}>
        <DialogContent data-testid="edit-password-dialog">
          <DialogHeader>
            <DialogTitle style={{ fontFamily: 'Space Grotesk, sans-serif' }}>Editar Contraseña</DialogTitle>
            <DialogDescription>Actualiza la información de tu contraseña</DialogDescription>
          </DialogHeader>
          <form onSubmit={handleEdit}>
            <div className="space-y-4 py-4">
              <div>
                <Label htmlFor="edit-title">Título *</Label>
                <Input
                  id="edit-title"
                  data-testid="edit-title-input"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  required
                />
              </div>
              <div>
                <Label htmlFor="edit-username">Usuario / Email</Label>
                <Input
                  id="edit-username"
                  data-testid="edit-username-input"
                  value={formData.username}
                  onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                />
              </div>
              <div>
                <Label htmlFor="edit-password">Nueva Contraseña (dejar vacío para mantener la actual)</Label>
                <Input
                  id="edit-password"
                  data-testid="edit-password-input"
                  type="password"
                  placeholder="••••••••"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                />
              </div>
              <div>
                <Label htmlFor="edit-url">URL</Label>
                <Input
                  id="edit-url"
                  data-testid="edit-url-input"
                  value={formData.url}
                  onChange={(e) => setFormData({ ...formData, url: e.target.value })}
                />
              </div>
              <div>
                <Label htmlFor="edit-notes">Notas</Label>
                <Textarea
                  id="edit-notes"
                  data-testid="edit-notes-input"
                  value={formData.notes}
                  onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                />
              </div>
            </div>
            <DialogFooter>
              <Button type="submit" data-testid="edit-password-submit">Actualizar</Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default PasswordManager;
