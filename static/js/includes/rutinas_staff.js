// Ventana "Gestión de Rutinas" (admin y recepción). Usa el catálogo de catalogo_ejercicios.js
function campoRutina(id) {
    return document.getElementById(id);
}

function claveRutinaElegida() {
    const destino = campoRutina('rutinaDestino').value;
    const select = campoRutina(destino === 'basica' ? 'rutinaBasica' : 'rutinaSocio');
    return `${destino}:${select.value}`;
}

// Pone en el selector de día el título de los días ya cargados y completa el campo Título
function actualizarDiasRutina() {
    const clave = claveRutinaElegida();
    const select = campoRutina('rutinaDia');
    Array.from(select.options).forEach((opcion) => {
        const bloque = document.querySelector(`[data-rutina="${clave}"] [data-dia="${opcion.value}"]`);
        const titulo = bloque?.dataset.titulo || '';
        opcion.textContent = `Día ${opcion.value}` + (titulo ? ` — ${titulo}` : (bloque ? ' (cargado)' : ''));
        opcion.dataset.titulo = titulo;
    });
    campoRutina('rutinaTitulo').value = select.selectedOptions[0]?.dataset.titulo || '';
}

// Muestra la lista que corresponde: las 3 predefinidas o la rutina del socio elegido
function mostrarListaRutinas() {
    const esBasica = campoRutina('rutinaDestino').value === 'basica';
    campoRutina('bloqueRutinaBasica').classList.toggle('hidden', !esBasica);
    campoRutina('bloqueRutinaSocio').classList.toggle('hidden', esBasica);
    campoRutina('listaRutinasBasicas').classList.toggle('hidden', !esBasica);
    campoRutina('listaRutinasSocios').classList.toggle('hidden', esBasica);

    document.querySelectorAll('.btn-tab-rutinas').forEach((btn) => {
        const activo = (btn.dataset.tab === 'basica') === esBasica;
        btn.className = 'btn-tab-rutinas px-4 py-2 font-bold text-xs rounded-xl cursor-pointer ' +
            (activo ? 'bg-blue-600 text-white' : 'bg-slate-800 text-slate-300 hover:text-white');
    });

    let hayDelSocio = false;
    const clave = claveRutinaElegida();
    document.querySelectorAll('#listaRutinasSocios [data-rutina]').forEach((bloque) => {
        const elegida = bloque.dataset.rutina === clave;
        bloque.classList.toggle('hidden', !elegida);
        hayDelSocio = hayDelSocio || elegida;
    });
    campoRutina('sinRutinaSocio').classList.toggle('hidden', hayDelSocio);
    actualizarDiasRutina();
}

function cambiarDestinoRutina(destino) {
    campoRutina('rutinaDestino').value = destino;
    mostrarListaRutinas();
}

function abrirModalEditarEjercicioStaff(btn) {
    campoRutina('staffEditEjId').value = btn.dataset.id;
    campoRutina('staffEditEjNombre').value = btn.dataset.nombre;
    campoRutina('staffEditEjSeries').value = btn.dataset.series;
    campoRutina('staffEditEjReps').value = btn.dataset.reps;
    campoRutina('staffEditEjDescanso').value = btn.dataset.descanso;
    campoRutina(btn.dataset.modal).classList.remove('hidden');
}

document.addEventListener('DOMContentLoaded', () => {
    const destino = campoRutina('rutinaDestino');
    if (!destino) return;

    // Después de agregar, editar o eliminar, la ventana vuelve a abrirse donde estaba
    const params = new URLSearchParams(window.location.search);
    const volverA = params.get('rutina');
    if (volverA) {
        destino.value = volverA;
        const select = campoRutina(volverA === 'basica' ? 'rutinaBasica' : 'rutinaSocio');
        if (params.get('id')) select.value = params.get('id');
        if (params.get('dia')) campoRutina('rutinaDia').value = params.get('dia');
        document.querySelector('[data-modal-rutinas]').classList.remove('hidden');
        history.replaceState(null, '', window.location.pathname);
    }
    mostrarListaRutinas();
    filtrarCatalogoHevy();
});
