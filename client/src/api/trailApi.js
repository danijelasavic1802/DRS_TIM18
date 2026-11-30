import http from './http';

/** Pretvara podatke forme u FormData (staza se salje zajedno sa slikom). */
function toFormData(data, imageFile) {
  const form = new FormData();
  Object.entries(data).forEach(([key, value]) => {
    if (key === 'steps') form.append('steps', JSON.stringify(value));
    else form.append(key, typeof value === 'boolean' ? String(value) : value);
  });
  if (imageFile) form.append('image', imageFile);
  return form;
}

export const trailApi = {
  list: (params) => http.get('/trails', { params }).then((r) => r.data),
  popular: () => http.get('/trails/popular').then((r) => r.data),
  mountains: () => http.get('/trails/mountains').then((r) => r.data),
  mine: () => http.get('/trails/mine').then((r) => r.data),
  favorites: () => http.get('/trails/favorites').then((r) => r.data),
  get: (id) => http.get(`/trails/${id}`).then((r) => r.data),
  create: (data, imageFile) => http.post('/trails', toFormData(data, imageFile)).then((r) => r.data),
  update: (id, data, imageFile) => http.put(`/trails/${id}`, toFormData(data, imageFile)).then((r) => r.data),
  remove: (id) => http.delete(`/trails/${id}`).then((r) => r.data),
  rate: (id, value) => http.put(`/trails/${id}/rating`, { value }).then((r) => r.data),
  addFavorite: (id) => http.post(`/trails/${id}/favorite`).then((r) => r.data),
  removeFavorite: (id) => http.delete(`/trails/${id}/favorite`).then((r) => r.data),
  comments: (id) => http.get(`/trails/${id}/comments`).then((r) => r.data),
  addComment: (id, { title, text }, imageFile) => {
    const form = new FormData();
    form.append('title', title);
    form.append('text', text);
    if (imageFile) form.append('image', imageFile);
    return http.post(`/trails/${id}/comments`, form).then((r) => r.data);
  },
  deleteComment: (id, commentId) => http.delete(`/trails/${id}/comments/${commentId}`).then((r) => r.data),
};

function logForm(data, imageFile, removeImage) {
  const form = new FormData();
  Object.entries(data).forEach(([k, v]) => form.append(k, v));
  if (imageFile) form.append('image', imageFile);
  if (removeImage) form.append('remove_image', 'true');
  return form;
}

export const logApi = {
  forTrail: (trailId) => http.get(`/trails/${trailId}/logs`).then((r) => r.data),
  create: (trailId, data, imageFile) => http.post(`/trails/${trailId}/logs`, logForm(data, imageFile)).then((r) => r.data),
  update: (id, data, imageFile, removeImage) => http.put(`/logs/${id}`, logForm(data, imageFile, removeImage)).then((r) => r.data),
  remove: (id) => http.delete(`/logs/${id}`).then((r) => r.data),
  mine: () => http.get('/logs/my').then((r) => r.data),
};

export const followApi = {
  follow: (trailId) => http.post(`/trails/${trailId}/follow`).then((r) => r.data),
  unfollow: (trailId) => http.delete(`/trails/${trailId}/follow`).then((r) => r.data),
};

export const notificationApi = {
  list: () => http.get('/notifications').then((r) => r.data),
  read: (id) => http.post(`/notifications/${id}/read`).then((r) => r.data),
  readAll: () => http.post('/notifications/read-all').then((r) => r.data),
};

export const authorApi = {
  get: (id) => http.get(`/authors/${id}`).then((r) => r.data),
  top: () => http.get('/authors/top').then((r) => r.data),
};

export const weatherApi = {
  forTrail: (trailId) => http.get(`/trails/${trailId}/weather`).then((r) => r.data),
  status: () => http.get('/admin/weather/status').then((r) => r.data),
  checkNow: () => http.post('/admin/weather/check').then((r) => r.data),
  simulateOutage: (enabled) => http.post('/admin/weather/simulate-outage', { enabled }).then((r) => r.data),
  clearCache: () => http.post('/admin/weather/clear-cache').then((r) => r.data),
};

export const reportApi = {
  overview: () => http.get('/admin/reports/overview').then((r) => r.data),
  list: () => http.get('/admin/reports').then((r) => r.data),
  create: () => http.post('/admin/reports').then((r) => r.data),
  download: async (id) => {
    // PDF se preuzima sa JWT tokenom, pa ga snimamo preko privremenog linka
    const response = await http.get(`/admin/reports/${id}/download`, { responseType: 'blob' });
    const url = URL.createObjectURL(response.data);
    const link = document.createElement('a');
    link.href = url;
    link.download = `izvestaj_${id}.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },
};
