// Helpers de validación para tareas

function validarTitulo(titulo) {
  if (titulo === null || titulo === undefined) return false;
  if (typeof titulo !== 'string') return false;
  return titulo.trim().length > 0;
}

function validarPrioridad(prioridad) {
  return ['baja', 'media', 'alta'].includes(prioridad);
}

function validarFechaISO(fecha) {
  if (typeof fecha !== 'string') return false;
  const regex = /^\d{4}-\d{2}-\d{2}$/;
  if (!regex.test(fecha)) return false;
  const d = new Date(fecha);
  return !isNaN(d.getTime());
}

function validarTarea(tarea) {
  const errores = [];
  if (!validarTitulo(tarea.titulo)) errores.push('titulo');
  if (tarea.prioridad && !validarPrioridad(tarea.prioridad)) errores.push('prioridad');
  if (tarea.fecha_limite && !validarFechaISO(tarea.fecha_limite)) errores.push('fecha_limite');
  return { valido: errores.length === 0, errores };
}

if (typeof module !== 'undefined') {
  module.exports = { validarTitulo, validarPrioridad, validarFechaISO, validarTarea };
}
