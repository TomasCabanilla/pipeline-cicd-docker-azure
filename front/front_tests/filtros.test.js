const {
  filtrarPorPrioridad,
  filtrarPorCategoria,
  filtrarPorEstado,
  buscarEnTareas,
  contarPorCategoria,
  tareasVencidas,
} = require('./filtros');

const tareas = [
  { titulo: 'Estudiar', descripcion: 'Ing soft', prioridad: 'alta', categoria: 'Facultad', completada: false },
  { titulo: 'Comprar leche', descripcion: 'Super', prioridad: 'baja', categoria: 'Personal', completada: true },
  { titulo: 'Reunión', descripcion: 'Con equipo', prioridad: 'media', categoria: 'Trabajo', completada: false },
  { titulo: 'Correr', descripcion: '5km', prioridad: 'media', categoria: 'Personal', completada: false },
];

describe('filtrarPorPrioridad', () => {
  test('filtra por prioridad alta', () => {
    const res = filtrarPorPrioridad(tareas, 'alta');
    expect(res).toHaveLength(1);
  });
  test('sin prioridad devuelve todas', () => {
    expect(filtrarPorPrioridad(tareas, '')).toHaveLength(4);
    expect(filtrarPorPrioridad(tareas, null)).toHaveLength(4);
  });
  test('prioridad sin matches devuelve vacío', () => {
    expect(filtrarPorPrioridad(tareas, 'urgente')).toEqual([]);
  });
});

describe('filtrarPorCategoria', () => {
  test('filtra case-insensitive', () => {
    expect(filtrarPorCategoria(tareas, 'personal')).toHaveLength(2);
    expect(filtrarPorCategoria(tareas, 'PERSONAL')).toHaveLength(2);
  });
  test('matchea parcial', () => {
    expect(filtrarPorCategoria(tareas, 'trab')).toHaveLength(1);
  });
  test('sin categoria devuelve todas', () => {
    expect(filtrarPorCategoria(tareas, '')).toHaveLength(4);
  });
});

describe('filtrarPorEstado', () => {
  test('completadas true', () => {
    expect(filtrarPorEstado(tareas, true)).toHaveLength(1);
  });
  test('completadas false', () => {
    expect(filtrarPorEstado(tareas, false)).toHaveLength(3);
  });
  test('sin filtro devuelve todas', () => {
    expect(filtrarPorEstado(tareas, null)).toHaveLength(4);
    expect(filtrarPorEstado(tareas, undefined)).toHaveLength(4);
  });
});

describe('buscarEnTareas', () => {
  test('busca en titulo case-insensitive', () => {
    expect(buscarEnTareas(tareas, 'estudiar')).toHaveLength(1);
    expect(buscarEnTareas(tareas, 'ESTUDIAR')).toHaveLength(1);
  });
  test('busca en descripcion', () => {
    expect(buscarEnTareas(tareas, 'equipo')).toHaveLength(1);
  });
  test('sin query devuelve vacío', () => {
    expect(buscarEnTareas(tareas, '')).toEqual([]);
  });
  test('sin match devuelve vacío', () => {
    expect(buscarEnTareas(tareas, 'xxx')).toEqual([]);
  });
});

describe('contarPorCategoria', () => {
  test('cuenta correctamente', () => {
    const conteo = contarPorCategoria(tareas);
    expect(conteo['Personal']).toBe(2);
    expect(conteo['Facultad']).toBe(1);
    expect(conteo['Trabajo']).toBe(1);
  });
  test('agrupa vacíos como "Sin categoría"', () => {
    const conteo = contarPorCategoria([{ categoria: '' }, {}]);
    expect(conteo['Sin categoría']).toBe(2);
  });
  test('array vacío devuelve objeto vacío', () => {
    expect(contarPorCategoria([])).toEqual({});
  });
});

describe('tareasVencidas', () => {
  const ahora = new Date('2026-06-15');
  test('detecta tarea vencida no completada', () => {
    const t = [{ fecha_limite: '2026-06-01', completada: false }];
    expect(tareasVencidas(t, ahora)).toHaveLength(1);
  });
  test('ignora tarea vencida pero completada', () => {
    const t = [{ fecha_limite: '2026-06-01', completada: true }];
    expect(tareasVencidas(t, ahora)).toHaveLength(0);
  });
  test('ignora tarea con fecha futura', () => {
    const t = [{ fecha_limite: '2026-12-01', completada: false }];
    expect(tareasVencidas(t, ahora)).toHaveLength(0);
  });
  test('ignora tarea sin fecha_limite', () => {
    const t = [{ completada: false }];
    expect(tareasVencidas(t, ahora)).toHaveLength(0);
  });
});
