/** Polje forme sa labelom i porukom o gresci. */
export default function FormField({ label, name, error, children, ...inputProps }) {
  return (
    <div className={`field ${error ? 'field--error' : ''}`}>
      <label htmlFor={name}>{label}</label>
      {children || <input id={name} name={name} {...inputProps} />}
      {error && <span className="field__error">{error}</span>}
    </div>
  );
}
