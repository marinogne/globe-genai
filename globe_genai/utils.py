def get_initials(name):
  """'Ada Lovelace' -> 'AL'; single-word names return only the initial."""
  parts = name.split()
  if not parts:
      return "?"
  if len(parts) == 1:
      return parts[0][0].upper()
  return (parts[0][0] + parts[-1][0]).upper()

def institution_key(value):
  """Normalize the ID (0, 0.0, '0') to the same text key used in the filename."""
  try:
      return str(int(float(value)))
  except (TypeError, ValueError):
      return str(value).strip()