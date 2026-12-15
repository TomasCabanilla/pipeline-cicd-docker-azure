// Helpers para formatear datos de tareas

const PRIORIDAD_ICONOS = { alta: '🔴', media: '🟡', baja: '🟢' };
const PRIORIDAD_TEXTO = { alta: 'Alta', media: 'Media', baja: 'Baja' };

function iconoPrioridad(prioridad) {
  return PRIORIDAD_ICONOS[prioridad] || '🟡';
}

function textoPrioridad(prioridad) {
  return PRIORIDAD_TEXTO[prioridad] || 'Media';
}

function estadoTarea(tarea) {
  return tarea.completada ? 'completada' : 'pendiente';
}

function badgeEstado(tarea) {
  return tarea.completada ? '✅ Completada' : '⏳ Pendiente';
}

function ordenarPorFechaCreacion(tareas, orden = 'desc') {
  const copia = [...tareas];
  copia.sort((a, b) => {
    const da = new Date(a.fecha_creacion).getTime();
    const db = new Date(b.fecha_creacion).getTime();
    return orden === 'asc' ? da - db : db - da;
  });
  return copia;
}

function resumenTarea(tarea) {
  const icono = iconoPrioridad(tarea.prioridad);
  const estado = badgeEstado(tarea);
  return `${icono} ${tarea.titulo} - ${estado}`;
}

if (typeof module !== 'undefined') {
  module.exports = {
    iconoPrioridad,
    textoPrioridad,
    estadoTarea,
    badgeEstado,
    ordenarPorFechaCreacion,
    resumenTarea,
  };
}
