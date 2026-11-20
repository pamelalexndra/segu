INSERT INTO
  categories (id, name)
VALUES
  (1, 'Objetos de colección'),
  (2, 'Arte y diseño'),
  (3, 'Sets y ediciones especiales') ON CONFLICT DO NOTHING;

-- Opcional: flask --app mercadolab seed crea por nombre las categorías que falten, cuentas y productos ficticios.