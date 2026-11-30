import http from './http';

export const userApi = {
  getProfile: () => http.get('/users/me').then((r) => r.data),
  updateProfile: (data) => http.put('/users/me', data).then((r) => r.data),
  changePassword: (data) => http.put('/users/me/password', data).then((r) => r.data),
  uploadImage: (file) => {
    const form = new FormData();
    form.append('image', file);
    return http.post('/users/me/image', form).then((r) => r.data);
  },
  deleteImage: () => http.delete('/users/me/image').then((r) => r.data),
};

export const roleRequestApi = {
  create: () => http.post('/role-requests').then((r) => r.data),
  mine: () => http.get('/role-requests/my').then((r) => r.data),
};

export const adminApi = {
  stats: () => http.get('/admin/stats').then((r) => r.data),
  users: () => http.get('/admin/users').then((r) => r.data),
  deleteUser: (id) => http.delete(`/admin/users/${id}`).then((r) => r.data),
  roleRequests: (status) => http.get('/admin/role-requests', { params: status ? { status } : {} }).then((r) => r.data),
  approve: (id) => http.post(`/admin/role-requests/${id}/approve`).then((r) => r.data),
  reject: (id, reason) => http.post(`/admin/role-requests/${id}/reject`, { reason }).then((r) => r.data),
};
