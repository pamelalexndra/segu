-- Instantánea de datos de MercadoLab generada desde PostgreSQL.
-- Ejecutar después de database/schema.sql.
BEGIN;

-- users: 3 fila(s)
INSERT INTO "users" ("id", "name", "email", "password_hash", "role", "active") VALUES
  (1, 'Ana Coleccionista', 'buyer@demo.invalid', 'scrypt:32768:8:1$PyMEoMb7c1penhlk$8a6e06ca9115ed107a5bc4804e2a8857060635ecc0d148522e3bd3496f0bb377861ab5db93e94b4007944ced60711b0224df65d2197b73ae69f9ed48cd5b642c', 'buyer', TRUE),
  (2, 'Estudio Norte', 'seller@demo.invalid', 'scrypt:32768:8:1$9NUYzMUSQG9zjFDz$61088bf87ecdb4e6c5ab431da30a9c3e4a735029db388079ed2903870409463a25bea91ae19cdfa10cfb3cd4f32a7095c2ccb3cd6cf950eaf6390fb1344c6bca', 'seller', TRUE),
  (3, 'Administración', 'admin@demo.invalid', 'scrypt:32768:8:1$7TLZRz12viLf8NFD$f4020517f41555abba55460c3378fd40804db8ff27496daac4fabfc8ca5bf51bce6a27da3a8eccfee5e819f93174250ced5ce45a142d339b6ed1c5e1ccbd0108', 'admin', TRUE) ON CONFLICT DO NOTHING;

SELECT setval(pg_get_serial_sequence('users', 'id'), (SELECT MAX(id) FROM "users"), TRUE);

-- categories: 6 fila(s)
INSERT INTO "categories" ("id", "name") VALUES
  (3, 'Sets y ediciones especiales'),
  (4, 'Objetos de colección'),
  (5, 'Arte y diseño'),
  (6, 'Figuras de acción'),
  (7, 'Peluches'),
  (8, 'Vehículos a escala') ON CONFLICT DO NOTHING;

-- products: 40 fila(s)
INSERT INTO "products" ("id", "seller_id", "category_id", "name", "description", "price", "stock", "active") VALUES
  (1, 2, 4, 'Cámara de colección', 'Una pieza singular seleccionada para tu colección.', 145.01, 11, TRUE),
  (2, 2, 5, 'Miniatura de dinosaurio', 'Una pieza singular seleccionada para tu colección. Datos e imagen ilustrativos.', 68.00, 8, FALSE),
  (3, 2, 3, 'Edición de archivo', 'Una pieza singular seleccionada para tu colección. Datos e imagen ilustrativos.', 39.50, 8, TRUE),
  (4, 2, 4, 'Vehículo a escala', 'Una pieza singular seleccionada para tu colección. Datos e imagen ilustrativos.', 92.00, 8, TRUE),
  (5, 2, 4, 'Oso de peluche clásico', 'Oso suave de felpa, ideal para abrazar y regalar.', 14.99, 25, TRUE),
  (6, 2, 4, 'Bloques de construcción 120 piezas', 'Set de bloques coloridos para construir figuras y estructuras.', 24.50, 42, TRUE),
  (7, 2, 4, 'Carro deportivo a escala', 'Automóvil de juguete con ruedas libres y diseño deportivo.', 9.99, 0, TRUE),
  (8, 2, 4, 'Muñeca con vestido rosa', 'Muñeca articulada con vestido y accesorios para juego imaginativo.', 19.75, 18, TRUE),
  (9, 2, 4, 'Rompecabezas de animales', 'Rompecabezas ilustrado para estimular atención y coordinación.', 11.50, 37, TRUE),
  (10, 2, 4, 'Robot articulado', 'Robot de juguete con extremidades móviles y acabado futurista.', 29.99, 12, TRUE),
  (11, 2, 4, 'Pelota de fútbol infantil', 'Pelota ligera para juegos recreativos al aire libre.', 12.00, 50, TRUE),
  (12, 2, 4, 'Tren de madera', 'Tren de madera con vagones acoplables y bordes redondeados.', 22.90, 7, TRUE),
  (13, 2, 4, 'Dinosaurio T-Rex de juguete', 'Figura de dinosaurio con textura y detalles realistas.', 16.99, 33, TRUE),
  (14, 2, 4, 'Juego de cocina infantil', 'Set con utensilios y alimentos de juguete para representar recetas.', 34.50, 5, TRUE),
  (15, 2, 4, 'Avión de juguete', 'Avión resistente y ligero para imaginar aventuras aéreas.', 13.25, 21, TRUE),
  (16, 2, 4, 'Pista de carreras', 'Circuito ensamblable con curvas y accesorios de carreras.', 39.99, 9, TRUE),
  (17, 2, 4, 'Camión de bomberos', 'Vehículo de rescate con escalera móvil y ruedas giratorias.', 18.50, 46, TRUE),
  (18, 2, 4, 'Set de plastilina', 'Masas de colores para crear formas y personajes.', 8.75, 31, TRUE),
  (19, 2, 4, 'Casita de muñecas', 'Casa en miniatura con varias habitaciones para juego creativo.', 49.99, 3, TRUE),
  (20, 2, 4, 'Juego de memoria', 'Tarjetas ilustradas para practicar memoria y concentración.', 7.99, 40, TRUE),
  (21, 2, 4, 'Ajedrez infantil', 'Juego de estrategia con tablero y piezas de fácil manejo.', 15.00, 14, TRUE),
  (22, 2, 4, 'Camión volquete', 'Camión de construcción con tolva basculante funcional.', 17.90, 0, TRUE),
  (23, 2, 4, 'Helicóptero de juguete', 'Helicóptero con hélices giratorias y diseño de rescate.', 14.50, 26, TRUE),
  (24, 2, 4, 'Kit de doctor', 'Maletín con instrumentos médicos de juguete para juego de roles.', 21.99, 17, TRUE),
  (25, 2, 4, 'Peluche de conejo', 'Conejo de felpa con orejas largas y acabado suave.', 13.99, 44, TRUE),
  (26, 2, 4, 'Patineta de dedos', 'Mini patineta para practicar trucos con los dedos.', 6.50, 28, TRUE),
  (27, 2, 4, 'Juego de bolos infantil', 'Set de pinos y pelota liviana para jugar en interiores.', 19.99, 6, TRUE),
  (28, 2, 4, 'Barco de juguete', 'Barquito de plástico para juegos de imaginación y agua.', 10.99, 35, TRUE),
  (29, 2, 4, 'Cubo Rubik 3x3', 'Cubo de colores para practicar lógica y resolución de problemas.', 8.99, 49, TRUE),
  (30, 2, 4, 'Set de animales de granja', 'Colección de figuras de animales para crear una granja.', 23.75, 15, TRUE),
  (31, 2, 4, 'Camioneta todoterreno', 'Vehículo de juguete robusto con ruedas grandes.', 20.00, 11, TRUE),
  (32, 2, 4, 'Guitarra infantil', 'Guitarra de juguete para explorar ritmos y sonidos.', 27.50, 4, TRUE),
  (33, 2, 4, 'Kit de burbujas', 'Juego de pompas de jabón para actividades al aire libre.', 5.99, 38, TRUE),
  (34, 2, 4, 'Balón de baloncesto mini', 'Balón pequeño de goma para practicar lanzamientos.', 11.99, 22, TRUE),
  (35, 2, 4, 'Títeres de animales', 'Títeres de mano para contar historias y dramatizar.', 18.99, 8, TRUE),
  (36, 2, 4, 'Laberinto de madera', 'Juego de destreza para guiar una bola por un recorrido.', 25.99, 19, TRUE),
  (37, 2, 4, 'Set de herramientas infantil', 'Caja con martillo, llave y herramientas de juguete.', 32.00, 2, TRUE),
  (38, 2, 4, 'Cometa arcoíris', 'Cometa ligera y colorida para volar al aire libre.', 14.25, 30, TRUE),
  (39, 2, 4, 'Juego de pesca magnética', 'Cañas y peces magnéticos para coordinación mano-ojo.', 16.50, 0, TRUE),
  (40, 2, 4, 'Cohete espacial de juguete', 'Nave espacial de juguete para imaginar misiones al espacio.', 28.99, 23, TRUE) ON CONFLICT DO NOTHING;

SELECT setval(pg_get_serial_sequence('products', 'id'), (SELECT MAX(id) FROM "products"), TRUE);

-- product_images: 1 fila(s)
INSERT INTO "product_images" ("id", "product_id", "filename") VALUES
  (1, 1, '3052f137c9ec791902f5205f050635808ecb9891.png') ON CONFLICT DO NOTHING;

SELECT setval(pg_get_serial_sequence('product_images', 'id'), (SELECT MAX(id) FROM "product_images"), TRUE);

-- orders: 1 fila(s)
INSERT INTO "orders" ("id", "buyer_id", "total", "created_at") VALUES
  (1, 1, 28.99, '2026-11-11T13:49:06.977161-06:00') ON CONFLICT DO NOTHING;

SELECT setval(pg_get_serial_sequence('orders', 'id'), (SELECT MAX(id) FROM "orders"), TRUE);

-- order_items: 1 fila(s)
INSERT INTO "order_items" ("id", "order_id", "product_id", "name", "quantity", "price") VALUES
  (1, 1, 40, 'Cohete espacial de juguete', 1, 28.99) ON CONFLICT DO NOTHING;

SELECT setval(pg_get_serial_sequence('order_it
ems', 'id'), (SELECT MAX(id) FROM "order_items"), TRUE);

-- invoices: 1 fila(s)
INSERT INTO "invoices" ("id", "order_id", "buyer_name", "buyer_email") VALUES
  (1, 1, 'Ana Coleccionista', 'buyer@demo.invalid') ON CONFLICT DO NOTHING;

SELECT setval(pg_get_serial_sequence('invoices', 'id'), (SELECT MAX(id) FROM "invoices"), TRUE);

-- collections: 0 fila(s)
-- warranty_documents: 0 fila(s)
COMMIT;
