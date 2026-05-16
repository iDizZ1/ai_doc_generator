import { useEffect, useState } from 'react';

import { adminService } from '../services/adminService';
import { AdminUser } from '../types/admin.types';
import { UserRole } from '../types/auth.types';
import { useSEO } from '../hooks/useSEO';

const AdminPanel = () => {
  useSEO({
    title: 'Админ-панель',
    noIndex: true,
  });

  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadUsers = async () => {
    try {
      setLoading(true);
      setError('');
      const data = await adminService.listUsers();
      setUsers(data);
    } catch (err: any) {
      setError(err.message || 'Ошибка загрузки пользователей');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const handleRoleChange = async (userId: string, role: UserRole) => {
    try {
      await adminService.updateUserRole(userId, role);
      await loadUsers();
    } catch (err: any) {
      setError(err.message || 'Ошибка изменения роли');
    }
  };

  const handleActivationToggle = async (userId: string, isActive: boolean) => {
    try {
      await adminService.setUserActive(userId, !isActive);
      await loadUsers();
    } catch (err: any) {
      setError(err.message || 'Ошибка изменения статуса пользователя');
    }
  };

  if (loading) {
    return <div style={{ padding: '24px' }}>Загрузка...</div>;
  }

  return (
    <div style={{ maxWidth: '980px', margin: '0 auto', padding: '24px' }}>
      <h1>Администрирование пользователей</h1>
      <p>Управление ролями и активностью пользователей.</p>

      {error && (
        <div style={{ color: '#b00020', marginBottom: '12px' }}>
          {error}
        </div>
      )}

      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead>
          <tr>
            <th style={{ textAlign: 'left', borderBottom: '1px solid #ddd', padding: '8px' }}>Email</th>
            <th style={{ textAlign: 'left', borderBottom: '1px solid #ddd', padding: '8px' }}>Имя</th>
            <th style={{ textAlign: 'left', borderBottom: '1px solid #ddd', padding: '8px' }}>Роль</th>
            <th style={{ textAlign: 'left', borderBottom: '1px solid #ddd', padding: '8px' }}>Статус</th>
            <th style={{ textAlign: 'left', borderBottom: '1px solid #ddd', padding: '8px' }}>Действия</th>
          </tr>
        </thead>
        <tbody>
          {users.map((user) => (
            <tr key={user.id}>
              <td style={{ borderBottom: '1px solid #eee', padding: '8px' }}>{user.email}</td>
              <td style={{ borderBottom: '1px solid #eee', padding: '8px' }}>{user.full_name || '-'}</td>
              <td style={{ borderBottom: '1px solid #eee', padding: '8px' }}>{user.role}</td>
              <td style={{ borderBottom: '1px solid #eee', padding: '8px' }}>
                {user.is_active ? 'Активен' : 'Неактивен'}
              </td>
              <td style={{ borderBottom: '1px solid #eee', padding: '8px' }}>
                <button onClick={() => handleRoleChange(user.id, user.role === 'admin' ? 'user' : 'admin')}>
                  {user.role === 'admin' ? 'Сделать user' : 'Сделать admin'}
                </button>
                <button
                  style={{ marginLeft: '8px' }}
                  onClick={() => handleActivationToggle(user.id, user.is_active)}
                >
                  {user.is_active ? 'Деактивировать' : 'Активировать'}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default AdminPanel;
