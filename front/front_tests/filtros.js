// Helpers de filtrado/búsqueda de tareas

function filtrarPorPrioridad(tareas, prioridad) {
  if (!prioridad) return tareas;
  return tareas.filter(t => t.prioridad === prioridad);
}

function filtrarPorCategoria(tareas, categoria) {
  if (!categoria) return tareas;
  const q = categoria.toLowerCase();
  return tareas.filter(t => (t.categoria || '').toLowerCase().includes(q));
}

function filtrarPorEstado(tareas, completada) {
  if (completada === undefined || completada === null) return tareas;
  return tareas.filter(t => Boolean(t.completada) === Boolean(completada));
}

function buscarEnTareas(tareas, query) {
  if (!query) return [];
  const q = query.toLowerCase();
  return tareas.filter(t =>
    (t.titulo || '').toLowerCase().includes(q) ||
    (t.descripcion || '').toLowerCase().includes(q)
  );
}

function contarPorCategoria(tareas) {
  const conteo = {};
  for (const t of tareas) {
    const cat = t.categoria || 'Sin categoría';
    conteo[cat] = (conteo[cat] || 0) + 1;
  }
  return conteo;
}

function tareasVencidas(tareas, ahora = new Date()) {
  return tareas.filter(t => {
    if (t.completada) return false;
    if (!t.fecha_limite) return false;
    return new Date(t.fecha_limite) < ahora;
  });
}

if (typeof module !== 'undefined') {
  module.exports = {
    filtrarPorPrioridad,
    filtrarPorCategoria,
    filtrarPorEstado,
    buscarEnTareas,
    contarPorCategoria,
    tareasVencidas,
  };
}
