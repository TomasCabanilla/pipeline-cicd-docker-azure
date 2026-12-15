const {
  iconoPrioridad,
  textoPrioridad,
  estadoTarea,
  badgeEstado,
  ordenarPorFechaCreacion,
  resumenTarea,
} = require('./formatters');

describe('iconoPrioridad', () => {
  test('devuelve icono para prioridad conocida', () => {
    expect(iconoPrioridad('alta')).toBe('🔴');
    expect(iconoPrioridad('media')).toBe('🟡');
    expect(iconoPrioridad('baja')).toBe('🟢');
  });
  test('fallback a media si prioridad desconocida', () => {
    expect(iconoPrioridad('xxx')).toBe('🟡');
    expect(iconoPrioridad(undefined)).toBe('🟡');
  });
});

describe('textoPrioridad', () => {
  test('devuelve texto para prioridad conocida', () => {
    expect(textoPrioridad('alta')).toBe('Alta');
    expect(textoPrioridad('media')).toBe('Media');
    expect(textoPrioridad('baja')).toBe('Baja');
  });
  test('fallback a Media', () => {
    expect(textoPrioridad('otro')).toBe('Media');
  });
});

describe('estadoTarea', () => {
  test('completada', () => {
    expect(estadoTarea({ completada: true })).toBe('completada');
  });
  test('pendiente', () => {
    expect(estadoTarea({ completada: false })).toBe('pendiente');
  });
});

describe('badgeEstado', () => {
  test('badge completada', () => {
    expect(badgeEstado({ completada: true })).toBe('✅ Completada');
  });
  test('badge pendiente', () => {
    expect(badgeEstado({ completada: false })).toBe('⏳ Pendiente');
  });
});

describe('ordenarPorFechaCreacion', () => {
  const tareas = [
    { titulo: 'a', fecha_creacion: '2026-01-01' },
    { titulo: 'b', fecha_creacion: '2026-03-01' },
    { titulo: 'c', fecha_creacion: '2026-02-01' },
  ];
  test('ordena desc por default', () => {
    const r = ordenarPorFechaCreacion(tareas);
    expect(r[0].titulo).toBe('b');
    expect(r[2].titulo).toBe('a');
  });
  test('ordena asc', () => {
    const r = ordenarPorFechaCreacion(tareas, 'asc');
    expect(r[0].titulo).toBe('a');
    expect(r[2].titulo).toBe('b');
  });
  test('no muta el original', () => {
    const original = [...tareas];
    ordenarPorFechaCreacion(tareas);
    expect(tareas).toEqual(original);
  });
});

describe('resumenTarea', () => {
  test('formatea correctamente', () => {
    const r = resumenTarea({ titulo: 'Test', prioridad: 'alta', completada: false });
    expect(r).toBe('🔴 Test - ⏳ Pendiente');
  });
  test('con completada', () => {
    const r = resumenTarea({ titulo: 'Fin', prioridad: 'baja', completada: true });
    expect(r).toBe('🟢 Fin - ✅ Completada');
  });
});
