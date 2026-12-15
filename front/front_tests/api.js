// Wrappers de las llamadas fetch a la API - unidad testeable

async function crearTarea(fetchFn, apiUrl, tarea) {
  const response = await fetchFn(`${apiUrl}/tareas`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(tarea),
  });
  if (!response.ok) throw new Error('Error al crear tarea');
  return response.json();
}

async function obtenerTareas(fetchFn, apiUrl) {
  const response = await fetchFn(`${apiUrl}/tareas`);
  if (!response.ok) throw new Error('Error al obtener tareas');
  return response.json();
}

async function eliminarTarea(fetchFn, apiUrl, id) {
  const response = await fetchFn(`${apiUrl}/tareas/${id}`, { method: 'DELETE' });
  return response.ok;
}

async function completarTarea(fetchFn, apiUrl, id) {
  const response = await fetchFn(`${apiUrl}/tareas/${id}/completar`, { method: 'PUT' });
  return response.ok;
}

async function buscarTareas(fetchFn, apiUrl, query) {
  if (!query || !query.trim()) throw new Error('Query vacío');
  const response = await fetchFn(`${apiUrl}/tareas/buscar?q=${encodeURIComponent(query)}`);
  if (!response.ok) throw new Error('Error de búsqueda');
  return response.json();
}

if (typeof module !== 'undefined') {
  module.exports = {
    crearTarea,
    obtenerTareas,
    eliminarTarea,
    completarTarea,
    buscarTareas,
  };
}
