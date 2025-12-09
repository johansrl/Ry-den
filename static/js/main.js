// main.js - Carga de productos y funcionalidad de la tienda

const contenedorProductos = document.querySelector("#contenedor-productos");
const botonesCategorias = document.querySelectorAll(".boton-categoria");
const tituloPrincipal = document.querySelector("#titulo-principal");
let botonesAgregar = document.querySelectorAll(".producto-agregar");
const numerito = document.querySelector("#numerito");

// Función para cargar productos desde la API
async function cargarProductosDesdeAPI() {
    try {
        const response = await fetch('/api/productos');
        const productos = await response.json();
        
        if (contenedorProductos) {
            cargarProductos(productos);
        }
        
        return productos;
    } catch (error) {
        console.error('Error cargando productos:', error);
        return [];
    }
}

// Función para cargar productos en la tienda
function cargarProductos(productosElegidos) {
    if (!contenedorProductos) return;
    
    contenedorProductos.innerHTML = "";
    
    productosElegidos.forEach(producto => {
        const div = document.createElement("div");
        div.classList.add("producto");
        div.innerHTML = `
            <img class="producto-imagen" src="${producto.imagen}" alt="${producto.titulo}">
            <div class="producto-detalles">
                <h3 class="producto-titulo">${producto.titulo}</h3>
                <p class="producto-precio">$${producto.precio.toLocaleString()}</p>
                <button class="producto-agregar" id="${producto.id}">Agregar</button>
            </div>
        `;
        
        contenedorProductos.append(div);
    });
    
    actualizarBotonesAgregar();
}

// Cargar productos al iniciar
cargarProductosDesdeAPI();

// Manejo de categorías
if (botonesCategorias) {
    botonesCategorias.forEach(boton => {
        boton.addEventListener("click", async (e) => {
            botonesCategorias.forEach(b => b.classList.remove("active"));
            e.currentTarget.classList.add("active");
            
            if (e.currentTarget.id !== "todos") {
                // Cargar productos por categoría
                try {
                    const response = await fetch(`/api/productos/categoria/${e.currentTarget.id}`);
                    const productos = await response.json();
                    
                    tituloPrincipal.innerText = e.currentTarget.textContent;
                    cargarProductos(productos);
                } catch (error) {
                    console.error('Error cargando categoría:', error);
                }
            } else {
                // Cargar todos los productos
                const productos = await cargarProductosDesdeAPI();
                tituloPrincipal.innerText = "Todos los productos";
                cargarProductos(productos);
            }
        });
    });
}

// Actualizar botones de agregar
function actualizarBotonesAgregar() {
    botonesAgregar = document.querySelectorAll(".producto-agregar");
    
    botonesAgregar.forEach(boton => {
        boton.addEventListener("click", async (e) => {
            const idBoton = e.currentTarget.id;
            await window.agregarAlCarrito(idBoton, 1);
        });
    });
}

// Inicializar contador del carrito
async function inicializarCarrito() {
    try {
        const response = await fetch('/api/carrito/info');
        const data = await response.json();
        
        if (data.success && numerito) {
            numerito.innerText = data.cantidad;
            if (data.cantidad > 0) {
                numerito.style.display = 'inline';
            }
        }
    } catch (error) {
        console.error('Error inicializando carrito:', error);
    }
}

// Inicializar cuando se carga la página
document.addEventListener('DOMContentLoaded', function() {
    inicializarCarrito();
    
    // Si hay un parámetro de éxito en la URL, mostrar mensaje
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.has('success')) {
        mostrarNotificacion('✅ Pedido realizado con éxito', 'success');
    }
});

// Función de notificación
function mostrarNotificacion(mensaje, tipo = 'success') {
    // Implementación simple de notificación
    if (typeof Swal !== 'undefined') {
        const Toast = Swal.mixin({
            toast: true,
            position: 'top-end',
            showConfirmButton: false,
            timer: 3000,
            timerProgressBar: true,
        });
        
        Toast.fire({
            icon: tipo,
            title: mensaje
        });
    } else {
        alert(mensaje);
    }
}