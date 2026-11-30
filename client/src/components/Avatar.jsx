import { initials, mediaUrl } from '../utils/format';

/** Profilna slika korisnika ili inicijali ako slika ne postoji. */
export default function Avatar({ user, size = 40 }) {
  const style = { width: size, height: size, fontSize: size * 0.4 };
  const url = mediaUrl(user?.profile_image);
  if (url) {
    return <img className="avatar" src={url} alt={`${user.first_name} ${user.last_name}`} style={style} />;
  }
  return <span className="avatar avatar--initials" style={style}>{initials(user)}</span>;
}
