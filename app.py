from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session, g
import mysql.connector
from mysql.connector import Error
import hashlib
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'ryudenj_secret_key_2025'

# Configuración de la base de datos
def get_db():
    """Obtener conexión a la base de datos"""
    if 'db' not in g:
        try:
            g.db = mysql.connector.connect(
                host='localhost',
                user='root',
                password='',
                database='ryudenj'
            )
        except Error as e:
            print(f"❌ Error conectando a MySQL: {e}")
            return None
    return g.db

def close_db(e=None):
    """Cerrar conexión a la base de datos"""
    db = g.pop('db', None)
    if db is not None:
        db.close()

app.teardown_appcontext(close_db)

# Hash de contraseñas
def hash_password(password):
    """Crear hash SHA256 de contraseña"""
    return hashlib.sha256(password.encode()).hexdigest()

# Decoradores para autenticación
def login_required(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Por favor inicia sesión primero', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

def admin_required(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Por favor inicia sesión primero', 'warning')
            return redirect(url_for('login'))
        
        if not session.get('es_admin'):
            flash('Acceso denegado. Solo administradores.', 'danger')
            return redirect(url_for('index'))
        
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

# ========== RUTAS PRINCIPALES ==========

@app.route('/')
def index():
    """Página principal"""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    # Obtener productos destacados
    cursor.execute("SELECT * FROM productos WHERE destacado = TRUE LIMIT 6")
    productos_destacados = cursor.fetchall()
    
    cursor.close()
    
    # Obtener cantidad en carrito de la sesión
    carrito_cantidad = 0
    if 'carrito' in session:
        carrito_cantidad = sum(item['cantidad'] for item in session['carrito'].values())
    
    return render_template('index.html', 
                         productos=productos_destacados,
                         nombre_restaurante="Ryūden",
                         carrito_cantidad=carrito_cantidad)

@app.route('/menu')
def menu():
    """Página del menú"""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM productos WHERE disponible = TRUE ORDER BY categoria, nombre")
    productos = cursor.fetchall()
    
    # Agrupar productos por categoría
    categorias = {}
    for producto in productos:
        categoria = producto['categoria']
        if categoria not in categorias:
            categorias[categoria] = []
        categorias[categoria].append(producto)
    
    cursor.close()
    
    return render_template('menu.html',
                         categorias=categorias,
                         nombre_restaurante="Ryūden")

@app.route('/nosotros')
def nosotros():
    """Página nosotros"""
    return render_template('nosotros.html', nombre_restaurante="Ryūden")

@app.route('/contacto')
def contacto():
    """Página contacto"""
    return render_template('contacto.html', nombre_restaurante="Ryūden")

@app.route('/testimonios')
def testimonios():
    """Página testimonios"""
    return render_template('testimonios.html', nombre_restaurante="Ryūden")

@app.route('/carrito')
def carrito():
    """Página del carrito"""
    # Obtener productos del carrito de la sesión
    carrito_items = []
    total = 0
    
    if 'carrito' in session:
        db = get_db()
        cursor = db.cursor(dictionary=True)
        
        for producto_id, item in session['carrito'].items():
            cursor.execute("SELECT * FROM productos WHERE nombre = %s", (producto_id,))
            producto = cursor.fetchone()
            
            if producto:
                subtotal = producto['precio'] * item['cantidad']
                total += subtotal
                
                carrito_items.append({
                    'id': producto_id,
                    'nombre': producto['nombre'],
                    'precio': producto['precio'],
                    'imagen': producto['imagen_url'],
                    'cantidad': item['cantidad'],
                    'subtotal': subtotal
                })
        
        cursor.close()
    
    return render_template('carrito.html', 
                         carrito_items=carrito_items,
                         total=total,
                         nombre_restaurante="Ryūden")

@app.route('/tienda')
def tienda():
    """Página de la tienda/carrito de compras"""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM productos WHERE disponible = TRUE")
    productos = cursor.fetchall()
    
    cursor.execute("SELECT DISTINCT categoria FROM productos")
    categorias = [cat['categoria'] for cat in cursor.fetchall()]
    
    cursor.close()
    
    # Obtener cantidad en carrito de la sesión
    carrito_cantidad = 0
    if 'carrito' in session:
        carrito_cantidad = sum(item['cantidad'] for item in session['carrito'].values())
    
    return render_template('index-carrito.html',
                         productos=productos,
                         categorias=categorias,
                         nombre_restaurante="Ryūden",
                         carrito_cantidad=carrito_cantidad)

# ========== API CARRITO ==========

@app.route('/api/carrito/agregar', methods=['POST'])
def agregar_al_carrito():
    """API para agregar producto al carrito"""
    try:
        data = request.get_json()
        producto_id = data.get('id')
        cantidad = data.get('cantidad', 1)
        
        db = get_db()
        cursor = db.cursor(dictionary=True)
        
        # Verificar que el producto existe
        cursor.execute("SELECT * FROM productos WHERE nombre = %s AND disponible = TRUE", (producto_id,))
        producto = cursor.fetchone()
        
        if not producto:
            return jsonify({'success': False, 'error': 'Producto no encontrado'}), 404
        
        # Inicializar carrito en sesión si no existe
        if 'carrito' not in session:
            session['carrito'] = {}
        
        # Agregar o actualizar producto en el carrito
        if producto_id in session['carrito']:
            session['carrito'][producto_id]['cantidad'] += cantidad
        else:
            session['carrito'][producto_id] = {
                'cantidad': cantidad,
                'nombre': producto['nombre'],
                'precio': float(producto['precio'])
            }
        
        # Guardar cambios en la sesión
        session.modified = True
        
        # Calcular cantidad total
        total_cantidad = sum(item['cantidad'] for item in session['carrito'].values())
        
        cursor.close()
        
        return jsonify({
            'success': True,
            'cantidad': total_cantidad,
            'carrito': session['carrito']
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/carrito/actualizar', methods=['POST'])
def actualizar_carrito():
    """API para actualizar cantidad de un producto en el carrito"""
    try:
        data = request.get_json()
        producto_id = data.get('id')
        cantidad = data.get('cantidad')
        
        if 'carrito' not in session or producto_id not in session['carrito']:
            return jsonify({'success': False, 'error': 'Producto no encontrado en el carrito'}), 404
        
        if cantidad <= 0:
            # Eliminar producto si cantidad es 0 o negativa
            del session['carrito'][producto_id]
        else:
            # Actualizar cantidad
            session['carrito'][producto_id]['cantidad'] = cantidad
        
        session.modified = True
        
        # Calcular total
        total = sum(item['precio'] * item['cantidad'] for item in session['carrito'].values())
        total_cantidad = sum(item['cantidad'] for item in session['carrito'].values())
        
        return jsonify({
            'success': True,
            'total': total,
            'cantidad': total_cantidad,
            'carrito': session['carrito']
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/carrito/eliminar/<producto_id>', methods=['DELETE'])
def eliminar_del_carrito(producto_id):
    """API para eliminar producto del carrito"""
    try:
        if 'carrito' in session and producto_id in session['carrito']:
            del session['carrito'][producto_id]
            session.modified = True
            
            total_cantidad = sum(item['cantidad'] for item in session['carrito'].values())
            
            return jsonify({
                'success': True,
                'cantidad': total_cantidad,
                'message': 'Producto eliminado del carrito'
            })
        else:
            return jsonify({'success': False, 'error': 'Producto no encontrado en el carrito'}), 404
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/carrito/vaciar', methods=['DELETE'])
def vaciar_carrito():
    """API para vaciar el carrito"""
    try:
        if 'carrito' in session:
            session['carrito'] = {}
            session.modified = True
            
            return jsonify({
                'success': True,
                'message': 'Carrito vaciado'
            })
        else:
            return jsonify({'success': False, 'error': 'El carrito ya está vacío'}), 404
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/carrito/info')
def obtener_info_carrito():
    """API para obtener información del carrito"""
    try:
        if 'carrito' not in session or not session['carrito']:
            return jsonify({
                'success': True,
                'vacio': True,
                'cantidad': 0,
                'total': 0,
                'carrito': {}
            })
        
        total = sum(item['precio'] * item['cantidad'] for item in session['carrito'].values())
        total_cantidad = sum(item['cantidad'] for item in session['carrito'].values())
        
        return jsonify({
            'success': True,
            'vacio': False,
            'cantidad': total_cantidad,
            'total': total,
            'carrito': session['carrito']
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ========== API PEDIDOS ==========

@app.route('/api/pedido/crear', methods=['POST'])
@login_required
def crear_pedido():
    """API para crear un pedido desde el carrito"""
    try:
        # Obtener datos del formulario
        direccion = request.form.get('direccion')
        telefono = request.form.get('telefono')
        notas = request.form.get('notas', '')
        
        if not direccion or not telefono:
            flash('Por favor completa la dirección y teléfono', 'danger')
            return redirect(url_for('carrito'))
        
        if 'carrito' not in session or not session['carrito']:
            flash('El carrito está vacío', 'warning')
            return redirect(url_for('carrito'))
        
        db = get_db()
        cursor = db.cursor()
        
        # Calcular total
        total = sum(item['precio'] * item['cantidad'] for item in session['carrito'].values())
        
        # Crear pedido
        cursor.execute("""
            INSERT INTO pedidos (usuario_id, total, direccion_entrega, telefono, notas, estado)
            VALUES (%s, %s, %s, %s, %s, 'pendiente')
        """, (session['user_id'], total, direccion, telefono, notas))
        
        pedido_id = cursor.lastrowid
        
        # Insertar items del pedido
        for producto_nombre, item in session['carrito'].items():
            # Obtener ID del producto
            cursor.execute("SELECT id, precio FROM productos WHERE nombre = %s", (producto_nombre,))
            producto = cursor.fetchone()
            
            if producto:
                producto_id, precio = producto
                
                cursor.execute("""
                    INSERT INTO pedido_items (pedido_id, producto_id, cantidad, precio_unitario)
                    VALUES (%s, %s, %s, %s)
                """, (pedido_id, producto_id, item['cantidad'], precio))
        
        db.commit()
        
        # Vaciar carrito después de crear el pedido
        session['carrito'] = {}
        session.modified = True
        
        flash(f'✅ Pedido #{pedido_id} creado exitosamente. Total: ${total:,.0f}', 'success')
        
        cursor.close()
        
        return redirect(url_for('index'))
        
    except Exception as e:
        flash(f'❌ Error al crear pedido: {str(e)}', 'danger')
        return redirect(url_for('carrito'))

# ========== AUTENTICACIÓN ==========

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Inicio de sesión"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = hash_password(password)
        
        db = get_db()
        cursor = db.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM usuarios WHERE username = %s AND password = %s", 
                      (username, hashed_password))
        user = cursor.fetchone()
        cursor.close()
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['es_admin'] = bool(user['es_admin'])
            session['nombre_completo'] = user['nombre_completo']
            
            # Mantener el carrito si existe
            if 'carrito_temp' in session:
                session['carrito'] = session['carrito_temp']
                session.pop('carrito_temp', None)
            
            flash(f'¡Bienvenido a Ryūden, {user["username"]}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Usuario o contraseña incorrectos', 'danger')
    
    return render_template('login.html', nombre_restaurante="Ryūden")

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registro de usuarios"""
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        nombre_completo = request.form.get('nombre_completo', '')
        telefono = request.form.get('telefono', '')
        
        # Validaciones
        if password != confirm_password:
            flash('Las contraseñas no coinciden', 'danger')
            return redirect(url_for('register'))
        
        if len(password) < 6:
            flash('La contraseña debe tener al menos 6 caracteres', 'danger')
            return redirect(url_for('register'))
        
        hashed_password = hash_password(password)
        
        db = get_db()
        cursor = db.cursor()
        
        try:
            # Verificar si el usuario ya existe
            cursor.execute("SELECT id FROM usuarios WHERE username = %s OR email = %s", 
                          (username, email))
            if cursor.fetchone():
                flash('El usuario o email ya está registrado', 'danger')
                return redirect(url_for('register'))
            
            # Insertar nuevo usuario
            cursor.execute("""
                INSERT INTO usuarios (username, email, password, nombre_completo, telefono, es_admin)
                VALUES (%s, %s, %s, %s, %s, FALSE)
            """, (username, email, hashed_password, nombre_completo, telefono))
            
            db.commit()
            flash('¡Registro exitoso! Ahora puedes iniciar sesión', 'success')
            return redirect(url_for('login'))
            
        except Error as e:
            db.rollback()
            flash(f'Error al registrar usuario: {str(e)}', 'danger')
        finally:
            cursor.close()
    
    return render_template('register.html', nombre_restaurante="Ryūden")

@app.route('/logout')
def logout():
    """Cerrar sesión"""
    # Guardar carrito temporalmente si el usuario no está registrado
    if 'user_id' not in session and 'carrito' in session:
        session['carrito_temp'] = session['carrito']
    
    session.clear()
    flash('Has cerrado sesión correctamente', 'info')
    return redirect(url_for('index'))

# ========== APIs PRODUCTOS ==========

@app.route('/api/productos')
def api_productos():
    """API para obtener todos los productos"""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM productos WHERE disponible = TRUE")
    productos = cursor.fetchall()
    
    cursor.close()
    
    # Formatear para el JavaScript del carrito
    productos_formateados = []
    for producto in productos:
        productos_formateados.append({
            'id': producto['nombre'],  # Usamos nombre como ID para compatibilidad
            'titulo': producto['nombre'],
            'imagen': producto['imagen_url'],
            'categoria': {
                'nombre': producto['categoria'],
                'id': producto['categoria'].lower().replace(' ', '_').replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u')
            },
            'precio': float(producto['precio'])
        })
    
    return jsonify(productos_formateados)

@app.route('/api/productos/categoria/<categoria>')
def productos_por_categoria(categoria):
    """API para obtener productos por categoría"""
    # Convertir ID de categoría a nombre
    categorias_map = {
        'entrantes': 'entrantes',
        'hamburguesas': 'Hamburguesas',
        'bowls_y_wraps': 'Bowls y Wraps',
        'acompanamientos': 'Acompañamientos',
        'postres': 'Postres'
    }
    
    categoria_nombre = categorias_map.get(categoria, categoria)
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM productos WHERE categoria = %s AND disponible = TRUE", 
                  (categoria_nombre,))
    productos = cursor.fetchall()
    
    cursor.close()
    
    return jsonify([{
        'id': p['nombre'],
        'titulo': p['nombre'],
        'imagen': p['imagen_url'],
        'precio': float(p['precio']),
        'descripcion': p['descripcion']
    } for p in productos])

# ========== ADMIN ==========

@app.route('/admin')
@admin_required
def admin_dashboard():
    """Panel de administración"""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    # Estadísticas
    cursor.execute("SELECT COUNT(*) as total FROM productos")
    total_productos = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM pedidos")
    total_pedidos = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM usuarios")
    total_usuarios = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM pedidos WHERE estado = 'pendiente'")
    pedidos_pendientes = cursor.fetchone()['total']
    
    # Pedidos recientes
    cursor.execute("""
        SELECT p.*, u.username 
        FROM pedidos p 
        LEFT JOIN usuarios u ON p.usuario_id = u.id 
        ORDER BY p.fecha_pedido DESC 
        LIMIT 5
    """)
    pedidos_recientes = cursor.fetchall()
    
    cursor.close()
    
    return render_template('admin/dashboard.html',
                         total_productos=total_productos,
                         total_pedidos=total_pedidos,
                         total_usuarios=total_usuarios,
                         pedidos_pendientes=pedidos_pendientes,
                         pedidos=pedidos_recientes,
                         nombre_restaurante="Ryūden")

# ... (resto del código admin igual que antes)

# ========== INICIALIZACIÓN ==========

def init_db():
    """Inicializar base de datos si no existe"""
    try:
        conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password='',
            database='ryudenj'
        )
        
        cursor = conn.cursor(dictionary=True)
        
        # Verificar si ya hay datos
        cursor.execute("SELECT COUNT(*) as count FROM usuarios")
        result = cursor.fetchone()
        
        if result['count'] == 0:
            # Insertar usuario admin y cliente
            admin_password = hash_password('admin123')
            cliente_password = hash_password('cliente123')
            
            cursor.execute("""
                INSERT INTO usuarios (username, email, password, nombre_completo, es_admin)
                VALUES ('admin', 'admin@ryudenj.com', %s, 'Administrador Ryūden', 1),
                       ('cliente', 'cliente@ryudenj.com', %s, 'Juan Pérez', 0)
            """, (admin_password, cliente_password))
            
            conn.commit()
            print("✅ Usuarios creados:")
            print("   - Admin: usuario: admin, contraseña: admin123")
            print("   - Cliente: usuario: cliente, contraseña: cliente123")
        
        cursor.close()
        conn.close()
        
        print("✅ Base de datos 'ryudenj' inicializada correctamente")
        
    except Error as e:
        print(f"❌ Error inicializando base de datos: {e}")

# ========== EJECUCIÓN ==========

if __name__ == '__main__':
    # Inicializar base de datos
    init_db()
    
    print("\n" + "="*60)
    print("🚀 SERVIDOR RYŪDEN CON CARRITO FUNCIONAL")
    print("="*60)
    print("🌐 URL principal: http://localhost:5000")
    print("🛒 Carrito: http://localhost:5000/carrito")
    print("🛍️ Tienda: http://localhost:5000/tienda")
    print("🔑 Admin: usuario: admin, contraseña: admin123")
    print("👤 Cliente: usuario: cliente, contraseña: cliente123")
    print("="*60 + "\n")
    
    app.run(debug=True, port=5000, host='0.0.0.0')