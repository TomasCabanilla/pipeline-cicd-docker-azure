const {
  validarTitulo,
  validarPrioridad,
  validarFechaISO,
  validarTarea,
} = require('./validaciones');

describe('validarTitulo', () => {
  test('acepta string no vacío', () => {
    expect(validarTitulo('Estudiar')).toBe(true);
  });
  test('rechaza string vacío', () => {
    expect(validarTitulo('')).toBe(false);
  });
  test('rechaza string con solo espacios', () => {
    expect(validarTitulo('   ')).toBe(false);
  });
  test('rechaza null', () => {
    expect(validarTitulo(null)).toBe(false);
  });
  test('rechaza undefined', () => {
    expect(validarTitulo(undefined)).toBe(false);
  });
  test('rechaza número', () => {
    expect(validarTitulo(123)).toBe(false);
  });
});

describe('validarPrioridad', () => {
  test('acepta baja/media/alta', () => {
    expect(validarPrioridad('baja')).toBe(true);
    expect(validarPrioridad('media')).toBe(true);
    expect(validarPrioridad('alta')).toBe(true);
  });
  test('rechaza valor no válido', () => {
    expect(validarPrioridad('urgente')).toBe(false);
    expect(validarPrioridad('')).toBe(false);
  });
});

describe('validarFechaISO', () => {
  test('acepta YYYY-MM-DD válida', () => {
    expect(validarFechaISO('2026-01-01')).toBe(true);
  });
  test('rechaza formato incorrecto', () => {
    expect(validarFechaISO('01/01/2026')).toBe(false);
    expect(validarFechaISO('2026-1-1')).toBe(false);
  });
  test('rechaza tipos no string', () => {
    expect(validarFechaISO(null)).toBe(false);
    expect(validarFechaISO(20260101)).toBe(false);
  });
  test('rechaza fecha inexistente', () => {
    expect(validarFechaISO('2026-13-45')).toBe(false);
  });
});

describe('validarTarea', () => {
  test('tarea válida con todos los campos', () => {
    const res = validarTarea({
      titulo: 'Test',
      prioridad: 'alta',
      fecha_limite: '2026-12-31',
    });
    expect(res.valido).toBe(true);
    expect(res.errores).toEqual([]);
  });
  test('marca titulo faltante', () => {
    const res = validarTarea({ titulo: '' });
    expect(res.valido).toBe(false);
    expect(res.errores).toContain('titulo');
  });
  test('marca prioridad mal', () => {
    const res = validarTarea({ titulo: 'ok', prioridad: 'wrong' });
    expect(res.valido).toBe(false);
    expect(res.errores).toContain('prioridad');
  });
  test('marca fecha mal', () => {
    const res = validarTarea({ titulo: 'ok', fecha_limite: 'no-fecha' });
    expect(res.valido).toBe(false);
    expect(res.errores).toContain('fecha_limite');
  });
  test('no requiere prioridad ni fecha si no vienen', () => {
    const res = validarTarea({ titulo: 'ok' });
    expect(res.valido).toBe(true);
  });
});
