import pytest
from conftest import csrf

def test_admin_panel_requires_admin_role(client, auth_app):
    """Verifica que solo el rol admin pueda ver el panel"""
    # Intento anónimo (sin sesión) -> Debe redirigir al login (302)
    assert client.get('/admin').status_code == 302
    
    # Intento como comprador -> Debe lanzar error de permisos (403 Forbidden)
    auth_app[1][1]['role'] = 'buyer'  # Modificamos el usuario falso a comprador
    with client.session_transaction() as session:
        session['uid'] = 1 # Simulamos que inició sesión
    assert client.get('/admin').status_code == 403
    
    # Intento como administrador -> Debe cargar la página (200 OK)
    auth_app[1][1]['role'] = 'admin'  # Le damos rol admin
    response = client.get('/admin')
    assert response.status_code == 200
    assert b'Gestion de la tienda' in response.data or b'Gesti\xc3\xb3n de la tienda' in response.data