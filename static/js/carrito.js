// carrito.js - Manejo del carrito de compras

// Inicializar carrito
let carrito = {};
let carritoActualizado = false;

// Elementos del DOM
const contenedorCarritoVacio = document.querySelector("#carrito-vacio");
const contenedorCarritoProductos = document.querySelector("#carrito-productos");
const contenedorCarritoAcciones = document.querySelector("#carrito-acciones");
const contenedorCarritoComprado = document.querySelector("#carrito-comprado");
const botonVaciar = document.querySelector("#carrito-acciones-vaciar");
const contenedorTotal = document.querySelector("#total");
const botonComprar = document.querySelector("#carrito-acciones-comprar");
const numeritoCarrito = document.querySelector("#numerito");

// Función para actualizar el contador del carrito en el navbar
function actualizarNumeritoCarrito(cantidad) {
    if (numeritoCarrito) {
        numeritoCarrito.textContent = cantidad;
        if (cantidad > 0) {
            numeritoCarrito.style.display = 'inline';
        } else {
            numeritoCarrito.style.display = 'none';
        }
    }
}

// Función para obtener el carrito del servidor
async function obtenerCarritoDelServidor() {
    try {
        const response = await fetch('/api/carrito/info');
        const data = await response.json();
        
        if (data.success) {
            carrito = data.carrito;
            actualizarNumeritoCarrito(data.cantidad);
            return data;
        }
    } catch (error) {
        console.error('Error obteniendo carrito:', error);
    }
    return { success: false, vacio: true, cantidad: 0, total: 0 };
}

// Función para agregar producto al carrito
async function agregarAlCarrito(id, cantidad = 1) {
    try {
        const response = await fetch('/api/carrito/agregar', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ id, cantidad })
        });
        
        const data = await response.json();
        
        if (data.success) {
            carrito = data.carrito;
            actualizarNumeritoCarrito(data.cantidad);
            
            // Mostrar notificación
            mostrarNotificacion('✅ Producto agregado al carrito');
            
            // Si estamos en la página del carrito, actualizarla
            if (window.location.pathname.includes('/carrito')) {
                cargarCarrito();
            }
            
            return data;
        } else {
            mostrarNotificacion('❌ Error: ' + data.error, 'error');
        }
    } catch (error) {
        console.error('Error agregando al carrito:', error);
        mostrarNotificacion('❌ Error de conexión', 'error');
    }
}

// Función para actualizar cantidad en el carrito
async function actualizarCantidadCarrito(id, cantidad) {
    try {
        const response = await fetch('/api/carrito/actualizar', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ id, cantidad })
        });
        
        const data = await response.json();
        
        if (data.success) {
            carrito = data.carrito;
            actualizarNumeritoCarrito(data.cantidad);
            
            // Actualizar la página del carrito si estamos en ella
            if (window.location.pathname.includes('/carrito')) {
                cargarCarrito();
            }
            
            return data;
        } else {
            mostrarNotificacion('❌ Error: ' + data.error, 'error');
        }
    } catch (error) {
        console.error('Error actualizando carrito:', error);
        mostrarNotificacion('❌ Error de conexión', 'error');
    }
}

// Función para eliminar producto del carrito
async function eliminarDelCarrito(id) {
    if (!confirm('¿Eliminar este producto del carrito?')) return;
    
    try {
        const response = await fetch(`/api/carrito/eliminar/${id}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            delete carrito[id];
            actualizarNumeritoCarrito(data.cantidad);
            mostrarNotificacion('🗑️ Producto eliminado');
            
            // Recargar el carrito
            if (window.location.pathname.includes('/carrito')) {
                cargarCarrito();
            }
        }
    } catch (error) {
        console.error('Error eliminando del carrito:', error);
        mostrarNotificacion('❌ Error de conexión', 'error');
    }
}

// Función para vaciar el carrito
async function vaciarCarrito() {
    if (!confirm('¿Estás seguro de vaciar el carrito?')) return;
    
    try {
        const response = await fetch('/api/carrito/vaciar', {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            carrito = {};
            actualizarNumeritoCarrito(0);
            mostrarNotificacion('🛒 Carrito vaciado');
            
            // Recargar el carrito
            if (window.location.pathname.includes('/carrito')) {
                cargarCarrito();
            }
        }
    } catch (error) {
        console.error('Error vaciando carrito:', error);
        mostrarNotificacion('❌ Error de conexión', 'error');
    }
}

// Función para cargar y mostrar el carrito en la página
async function cargarCarrito() {
    if (!contenedorCarritoVacio) return; // No estamos en la página del carrito
    
    const data = await obtenerCarritoDelServidor();
    
    if (!data || data.vacio || Object.keys(carrito).length === 0) {
        // Carrito vacío
        contenedorCarritoVacio.classList.remove("disabled");
        contenedorCarritoProductos.classList.add("disabled");
        contenedorCarritoAcciones.classList.add("disabled");
        contenedorCarritoComprado.classList.add("disabled");
    } else {
        // Carrito con productos
        contenedorCarritoVacio.classList.add("disabled");
        contenedorCarritoProductos.classList.remove("disabled");
        contenedorCarritoAcciones.classList.remove("disabled");
        contenedorCarritoComprado.classList.add("disabled");
        
        // Limpiar contenedor
        contenedorCarritoProductos.innerHTML = "";
        
        let total = 0;
        
        // Crear elementos para cada producto en el carrito
        for (const [productoId, item] of Object.entries(carrito)) {
            const subtotal = item.precio * item.cantidad;
            total += subtotal;
            
            const div = document.createElement("div");
            div.classList.add("carrito-producto");
            div.innerHTML = `
                <img class="carrito-producto-imagen" src="${await obtenerImagenProducto(productoId)}" alt="${item.nombre}">
                <div class="carrito-producto-titulo">
                    <small>Producto</small>
                    <h3>${item.nombre}</h3>
                </div>
                <div class="carrito-producto-cantidad">
                    <small>Cantidad</small>
                    <div class="cantidad-controls">
                        <button class="cantidad-btn disminuir" data-id="${productoId}">-</button>
                        <span class="cantidad">${item.cantidad}</span>
                        <button class="cantidad-btn aumentar" data-id="${productoId}">+</button>
                    </div>
                </div>
                <div class="carrito-producto-precio">
                    <small>Precio Unitario</small>
                    <p>$${item.precio.toLocaleString()}</p>
                </div>
                <div class="carrito-producto-subtotal">
                    <small>Subtotal</small>
                    <p>$${subtotal.toLocaleString()}</p>
                </div>
                <button class="carrito-producto-eliminar" data-id="${productoId}">
                    <i class="bi bi-trash-fill"></i>
                </button>
            `;
            
            contenedorCarritoProductos.appendChild(div);
        }
        
        // Actualizar total
        if (contenedorTotal) {
            contenedorTotal.textContent = `$${total.toLocaleString()}`;
        }
        
        // Agregar event listeners a los botones
        agregarEventListenersCarrito();
    }
}

// Función auxiliar para obtener la imagen de un producto
async function obtenerImagenProducto(productoId) {
    try {
        // Primero intentar obtener de la API de productos
        const response = await fetch('/api/productos');
        const productos = await response.json();
        const producto = productos.find(p => p.id === productoId);
        
        if (producto && producto.imagen) {
            return producto.imagen;
        }
    } catch (error) {
        console.error('Error obteniendo imagen:', error);
    }
    
    // Imagen por defecto si no se encuentra
    return 'https://via.placeholder.com/100x100/cccccc/666666?text=Producto';
}

// Función para agregar event listeners a los elementos del carrito
function agregarEventListenersCarrito() {
    // Botones de aumentar cantidad
    document.querySelectorAll('.cantidad-btn.aumentar').forEach(boton => {
        boton.addEventListener('click', (e) => {
            const productoId = e.target.dataset.id;
            const cantidadElement = e.target.parentElement.querySelector('.cantidad');
            const nuevaCantidad = parseInt(cantidadElement.textContent) + 1;
            
            actualizarCantidadCarrito(productoId, nuevaCantidad);
        });
    });
    
    // Botones de disminuir cantidad
    document.querySelectorAll('.cantidad-btn.disminuir').forEach(boton => {
        boton.addEventListener('click', (e) => {
            const productoId = e.target.dataset.id;
            const cantidadElement = e.target.parentElement.querySelector('.cantidad');
            let nuevaCantidad = parseInt(cantidadElement.textContent) - 1;
            
            if (nuevaCantidad < 1) nuevaCantidad = 1;
            
            actualizarCantidadCarrito(productoId, nuevaCantidad);
        });
    });
    
    // Botones de eliminar
    document.querySelectorAll('.carrito-producto-eliminar').forEach(boton => {
        boton.addEventListener('click', (e) => {
            const productoId = e.target.closest('button').dataset.id;
            eliminarDelCarrito(productoId);
        });
    });
    
    // Botón vaciar carrito
    if (botonVaciar) {
        botonVaciar.addEventListener('click', vaciarCarrito);
    }
    
    // Botón comprar
    if (botonComprar) {
        botonComprar.addEventListener('click', () => {
            // Verificar si el usuario está autenticado
            fetch('/api/carrito/info')
                .then(response => response.json())
                .then(data => {
                    if (data.vacio) {
                        mostrarNotificacion('🛒 El carrito está vacío', 'warning');
                        return;
                    }
                    
                    // Mostrar formulario de compra
                    mostrarFormularioCompra(data.total);
                })
                .catch(error => {
                    console.error('Error:', error);
                    mostrarNotificacion('❌ Error de conexión', 'error');
                });
        });
    }
}

// Función para mostrar formulario de compra
function mostrarFormularioCompra(total) {
    Swal.fire({
        title: 'Finalizar Compra',
        html: `
            <form id="formulario-compra">
                <div class="form-group">
                    <label for="direccion">Dirección de Entrega:</label>
                    <input type="text" id="direccion" class="swal2-input" placeholder="Calle, número, ciudad" required>
                </div>
                <div class="form-group">
                    <label for="telefono">Teléfono:</label>
                    <input type="tel" id="telefono" class="swal2-input" placeholder="Ej: 3112345678" required>
                </div>
                <div class="form-group">
                    <label for="notas">Notas adicionales:</label>
                    <textarea id="notas" class="swal2-textarea" placeholder="Instrucciones especiales, alergias, etc."></textarea>
                </div>
                <div class="total-info">
                    <h4>Total a pagar: $${total.toLocaleString()}</h4>
                </div>
            </form>
        `,
        showCancelButton: true,
        confirmButtonText: 'Confirmar Pedido',
        cancelButtonText: 'Cancelar',
        showLoaderOnConfirm: true,
        preConfirm: () => {
            const direccion = document.getElementById('direccion').value;
            const telefono = document.getElementById('telefono').value;
            const notas = document.getElementById('notas').value;
            
            if (!direccion || !telefono) {
                Swal.showValidationMessage('Por favor completa la dirección y teléfono');
                return false;
            }
            
            // Enviar pedido al servidor
            const formData = new FormData();
            formData.append('direccion', direccion);
            formData.append('telefono', telefono);
            formData.append('notas', notas);
            
            return fetch('/api/pedido/crear', {
                method: 'POST',
                body: formData
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error('Error al crear pedido');
                }
                return response;
            })
            .catch(error => {
                Swal.showValidationMessage(`Error: ${error}`);
            });
        }
    }).then((result) => {
        if (result.isConfirmed) {
            Swal.fire({
                title: '✅ Pedido Confirmado',
                text: 'Tu pedido ha sido creado exitosamente. Te contactaremos pronto.',
                icon: 'success',
                confirmButtonText: 'Aceptar'
            }).then(() => {
                // Redirigir a la página principal
                window.location.href = '/';
            });
        }
    });
}

// Función para mostrar notificaciones
function mostrarNotificacion(mensaje, tipo = 'success') {
    // Usar SweetAlert para notificaciones
    const Toast = Swal.mixin({
        toast: true,
        position: 'top-end',
        showConfirmButton: false,
        timer: 3000,
        timerProgressBar: true,
        didOpen: (toast) => {
            toast.addEventListener('mouseenter', Swal.stopTimer);
            toast.addEventListener('mouseleave', Swal.resumeTimer);
        }
    });
    
    Toast.fire({
        icon: tipo,
        title: mensaje
    });
}

// Event listeners para botones de agregar al carrito en la tienda
document.addEventListener('DOMContentLoaded', function() {
    // Inicializar carrito
    obtenerCarritoDelServidor();
    
    // Si estamos en la página del carrito, cargarlo
    if (window.location.pathname.includes('/carrito')) {
        cargarCarrito();
    }
    
    // Agregar event listeners a los botones "Agregar" en la tienda
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('producto-agregar')) {
            const productoId = e.target.id;
            agregarAlCarrito(productoId, 1);
            e.preventDefault();
        }
        
        // También manejar botones en la página principal y menú
        if (e.target.closest('.btn') && e.target.closest('.btn').textContent.includes('Ordenar') ||
            e.target.closest('.btn') && e.target.closest('.btn').textContent.includes('Agregar')) {
            const productoElement = e.target.closest('.menu-item') || e.target.closest('.producto-card') || e.target.closest('.menu-item');
            if (productoElement) {
                const productoNombre = productoElement.querySelector('.menu-name')?.textContent || 
                                      productoElement.querySelector('.producto-titulo')?.textContent ||
                                      productoElement.querySelector('h3')?.textContent;
                
                if (productoNombre) {
                    agregarAlCarrito(productoNombre.trim(), 1);
                    e.preventDefault();
                }
            }
        }
    });
    
    // Actualizar carrito cada 30 segundos (para sincronización entre pestañas)
    setInterval(() => {
        if (carritoActualizado) {
            obtenerCarritoDelServidor();
            carritoActualizado = false;
        }
    }, 30000);
});

// Exportar funciones para uso en otros scripts
window.agregarAlCarrito = agregarAlCarrito;
window.eliminarDelCarrito = eliminarDelCarrito;
window.vaciarCarrito = vaciarCarrito;
window.cargarCarrito = cargarCarrito;