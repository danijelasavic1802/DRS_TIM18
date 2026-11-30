import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import { AuthProvider } from './context/AuthContext';
import { RealtimeProvider } from './context/RealtimeContext';
import { ToastProvider } from './context/ToastContext';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  // Bez React.StrictMode: u razvoju bi on svaki zahtev slao dvaput
  // (pa bi npr. lista popularnih staza uvek izgledala kao da je stigla iz keša).
  <BrowserRouter>
    <ToastProvider>
      <AuthProvider>
        <RealtimeProvider>
          <App />
        </RealtimeProvider>
      </AuthProvider>
    </ToastProvider>
  </BrowserRouter>,
);
