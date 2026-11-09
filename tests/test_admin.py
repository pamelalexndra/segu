import pytest
from conftest import csrf

def test_admin_panel_requires_admin_role(client, auth_app):
    """Verifica que solo el rol admin pueda ver el panel"""
    # 1. Intento anónimo (sin sesión) -> Debe redirigir al login (302)
    assert client.get('/admin').status_code == 302
    
    # 2. Intento como comprador -> Debe lanzar error de permisos (403 Forbidden)
    auth_app[1][1]['role'] = 'buyer'  # Modificamos el usuario falso a comprador
    with client.session_transaction() as session:
        session['uid'] = 1 # Simulamos que inició sesión
    assert client.get('/admin').status_code == 403
    
    # 3. Intento como administrador -> Debe cargar la página (200 OK)
    auth_app[1][1]['role'] = 'admin'  # Le damos rol admin
    response = client.get('/admin')
    assert response.status_code == 200
    assert b'Gestion de la tienda' in response.data or b'Gesti\xc3\xb3n de la tienda' in response.data

def test_admin_cannot_demote_or_delete_self(client, auth_app):
    """Verifica que el administrador no pueda auto-sabotear su cuenta."""
    token = csrf(client)
    
    # Configuramos la sesión para ser el administrador (uid = 1)
    auth_app[1][1]['role'] = 'admin'
    with client.session_transaction() as session:
        session['uid'] = 1

    # 1. Intento de degradación (quitarse el rol admin)
    response_edit = client.post('/admin/users/1/edit', data={
        'csrf': token,
        'name': 'Admin Rebelde',
        'email': 'admin@demo.invalid',
        'role': 'buyer'
    })
    # Esperamos un error 400 y el mensaje de protección
    assert response_edit.status_code == 400
    assert b'No puedes quitar tu propio rol administrador' in response_edit.data

    # 2. Intento de auto-eliminación
    response_delete = client.post('/admin/users/1/delete', data={
        'csrf': token,
        'confirm': 'yes'
    })
    # Esperamos un error 400 y el mensaje de protección
    assert response_delete.status_code == 400
    assert b'No puedes eliminar tu propia cuenta' in response_delete.data

def test_admin_cannot_demote_active_seller(client, auth_app, monkeypatch):
    """Impide quitarle el rol a un vendedor si aún tiene productos activos."""
    import mercadolab.admin as admin
    token = csrf(client)
    
    # 1. Configuramos al administrador en la sesión (uid=1)
    auth_app[1][1]['role'] = 'admin'
    with client.session_transaction() as session:
        session['uid'] = 1
        
    # 2. Inyectamos un nuevo usuario vendedor (uid=2) en nuestra memoria simulada
    auth_app[1][2] = {
        'id': 2, 'name': 'El Vendedor', 
        'email': 'seller@demo.invalid', 
        'role': 'seller', 'active': True, 'password_hash': 'hash'
    }
    
    # 3. Interceptamos la consulta SQL (usando monkeypatch) para simular productos activos
    original_query = admin.query
    def mock_query(sql, args=(), one=False):
        if 'FROM products WHERE seller_id' in sql:
            return {'id': 99}  # Simulamos que tiene al menos un producto (id=99)
        return original_query(sql, args, one)
        
    monkeypatch.setattr(admin, 'query', mock_query)
    
    # 4. Intentamos degradar al vendedor cambiándole el rol a 'buyer'
    response = client.post('/admin/users/2/edit', data={
        'csrf': token,
        'name': 'El Vendedor',
        'email': 'seller@demo.invalid',
        'role': 'buyer'
    })
    
    # 5. Verificamos que la plataforma bloquee el cambio con un error 400
    assert response.status_code == 400
    assert b'Reasigna o elimina sus productos antes' in response.data

def test_admin_logical_delete_cascades_to_products(client, auth_app, monkeypatch):
    """Verifica que al eliminar un usuario, la baja sea lógica y oculte sus productos."""
    import mercadolab.admin as admin
    token = csrf(client)
    
    # 1. Sesión de administrador (uid=1)
    auth_app[1][1]['role'] = 'admin'
    with client.session_transaction() as session:
        session['uid'] = 1
        
    # 2. Inyectamos a la víctima (uid=3)
    auth_app[1][3] = {
        'id': 3, 'name': 'Víctima', 'email': 'baja@demo.invalid', 
        'role': 'buyer', 'active': True, 'password_hash': 'hash'
    }
    
    # 3. Engañamos a la consulta de validación inicial para que confirme que el usuario existe
    original_query = admin.query
    def mock_query(sql, args=(), one=False):
        if 'SELECT id FROM users WHERE id' in sql:
            return {'id': 3}
        return original_query(sql, args, one)
    monkeypatch.setattr(admin, 'query', mock_query)

    # 4. Disparamos la eliminación confirmada
    response = client.post('/admin/users/3/delete', data={
        'csrf': token,
        'confirm': 'yes'
    })
    
    # 5. Verificamos que redirija al panel sin errores (302)
    assert response.status_code == 302
    
    # 6. Extraemos las escrituras interceptadas y confirmamos las dos bajas lógicas
    writes = auth_app[2]
    assert any('UPDATE users SET active=FALSE' in sql[0] for sql in writes)
    assert any('UPDATE products SET active=FALSE' in sql[0] for sql in writes)


def test_admin_rejects_invalid_email_format(client, auth_app):
    """Verifica que el admin no pueda crear cuentas con correos sin dominio."""
    token = csrf(client)
    
    auth_app[1][1]['role'] = 'admin'
    with client.session_transaction() as session:
        session['uid'] = 1

    # Intentamos crear un usuario con un correo sin punto en el dominio
    response = client.post('/admin/users/new', data={
        'csrf': token,
        'name': 'Correo Malo',
        'email': 'invalido@localhost',
        'role': 'buyer',
        'password': 'password-demo-123'
    })
    
    # Verificamos que el sistema lo rechace con un error 400
    assert response.status_code == 400
    assert b'Correo o rol inv' in response.data

def test_admin_search_preserves_query_in_input(client, auth_app):
    """Verifica que la barra de búsqueda no se vacíe tras realizar una consulta."""
    auth_app[1][1]['role'] = 'admin'
    with client.session_transaction() as session:
        session['uid'] = 1
        
    # Simulamos una búsqueda con el término "juguete"
    response = client.get('/admin?q=juguete')
    
    assert response.status_code == 200
    # Verificamos que el HTML renderizado contenga el valor inyectado en el input
    assert b'value="juguete"' in response.data

def test_admin_edit_user_preserves_password_if_blank(client, auth_app):
    """Verifica que editar un usuario sin enviar contraseña no altere su seguridad."""
    token = csrf(client)

    # 1. Sesión de administrador (uid=1)
    auth_app[1][1]['role'] = 'admin'
    with client.session_transaction() as session:
        session['uid'] = 1

    # 2. Inyectamos a un usuario cualquiera (uid=4) con un hash simulado
    auth_app[1][4] = {
        'id': 4, 'name': 'Sujeto', 'email': 'sujeto@demo.invalid',
        'role': 'buyer', 'active': True, 'password_hash': 'viejo-hash-secreto'
    }

    # 3. El admin edita solo el nombre, dejando el password vacío
    response = client.post('/admin/users/4/edit', data={
        'csrf': token,
        'name': 'Sujeto Editado',
        'email': 'sujeto@demo.invalid',
        'role': 'buyer',
        'password': ''
    })

    # Debe redirigir con éxito
    assert response.status_code == 302

    # 4. Revisamos las órdenes de escritura interceptadas (auth_app[2])
    writes = auth_app[2]

    # Verificamos que se ordenó actualizar los datos básicos
    assert any('UPDATE users SET name=%s,email=%s,role=%s' in sql[0] for sql in writes)

    # Verificamos que NINGUNA orden de escritura intentó tocar el password_hash
    assert not any('password_hash' in sql[0] for sql in writes)