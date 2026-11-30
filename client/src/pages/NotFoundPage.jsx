import { Link } from 'react-router-dom';

export default function NotFoundPage() {
  return (
    <div className="container center">
      <h1>404</h1>
      <p>Stranica nije pronađena.</p>
      <Link to="/" className="btn">Nazad na početnu</Link>
    </div>
  );
}
