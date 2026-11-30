import { useEffect, useRef, useState } from 'react';

export const MAX_IMAGE_MB = 5;

/** Provera slike pre slanja (ista pravila kao na serveru). */
export function checkImage(file) {
  if (!/^image\/(jpeg|png|webp|gif)$/.test(file.type)) return 'Dozvoljeni formati slike su: JPG, PNG, WEBP i GIF.';
  if (file.size > MAX_IMAGE_MB * 1024 * 1024) return `Slika može imati najviše ${MAX_IMAGE_MB} MB.`;
  return null;
}

/** Izbor slike sa pregledom pre slanja. */
export default function ImagePicker({ file, onChange, currentUrl, error, label = 'Slika', buttonText = 'Izaberi sliku' }) {
  const inputRef = useRef(null);
  const [preview, setPreview] = useState(null);
  const [localError, setLocalError] = useState('');

  useEffect(() => {
    if (!file) {
      setPreview(null);
      return undefined;
    }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const handleFile = (e) => {
    const selected = e.target.files?.[0];
    e.target.value = '';
    if (!selected) return;
    const msg = checkImage(selected);
    setLocalError(msg || '');
    if (!msg) onChange(selected);
  };

  const shown = preview || currentUrl;
  const message = localError || error;

  return (
    <div className={`field ${message ? 'field--error' : ''}`}>
      <label>{label}</label>
      <div className="image-picker">
        {shown && <img src={shown} alt="Pregled" className="image-picker__preview" />}
        <div className="row-actions">
          <input ref={inputRef} type="file" accept="image/jpeg,image/png,image/webp,image/gif" hidden onChange={handleFile} />
          <button type="button" className="btn btn--small btn--outline" onClick={() => inputRef.current.click()}>
            {shown ? 'Promeni sliku' : buttonText}
          </button>
          {file && (
            <button type="button" className="btn btn--small btn--outline" onClick={() => onChange(null)}>Poništi</button>
          )}
          <span className="muted small">JPG, PNG, WEBP ili GIF, do {MAX_IMAGE_MB} MB</span>
        </div>
      </div>
      {message && <span className="field__error">{message}</span>}
    </div>
  );
}
