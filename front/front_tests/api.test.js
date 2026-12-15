const {
  crearTarea,
  obtenerTareas,
  eliminarTarea,
  completarTarea,
  buscarTareas,
} = require('./api');

const API_URL = 'http://localhost:8000';

function fakeFetchOk(payload) {
  return jest.fn(() =>
    Promise.resolve({
      ok: true,
      json: () => Promise.resolve(payload),
    })
  );
}

function fakeFetchError() {
  return jest.fn(() =>
    Promise.resolve({
      ok: false,
      json: () => Promise.resolve({ error: 'boom' }),
    })
  );
}

describe('crearTarea', () => {
  test('llama al endpoint con el body correcto', async () => {
    const fetchMock = fakeFetchOk({ tarea: { titulo: 'X' } });
    const res = await crearTarea(fetchMock, API_URL, { titulo: 'X' });
    expect(res.tarea.titulo).toBe('X');
    expect(fetchMock).toHaveBeenCalledWith(
      `${API_URL}/tareas`,
      expect.objectContaining({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      })
    );
  });
  test('tira error si response no ok', async () => {
    const fetchMock = fakeFetchError();
    await expect(crearTarea(fetchMock, API_URL, {})).rejects.toThrow('Error al crear tarea');
  });
});

describe('obtenerTareas', () => {
  test('devuelve el JSON del server', async () => {
    const fetchMock = fakeFetchOk({ tareas: [], total: 0 });
    const res = await obtenerTareas(fetchMock, API_URL);
    expect(res.total).toBe(0);
  });
  test('tira error si response no ok', async () => {
    const fetchMock = fakeFetchError();
    await expect(obtenerTareas(fetchMock, API_URL)).rejects.toThrow();
  });
});

describe('eliminarTarea', () => {
  test('llama DELETE y devuelve true', async () => {
    const fetchMock = fakeFetchOk({});
    const ok = await eliminarTarea(fetchMock, API_URL, 'abc123');
    expect(ok).toBe(true);
    expect(fetchMock).toHaveBeenCalledWith(
      `${API_URL}/tareas/abc123`,
      expect.objectContaining({ method: 'DELETE' })
    );
  });
  test('devuelve false si response no ok', async () => {
    const fetchMock = fakeFetchError();
    const ok = await eliminarTarea(fetchMock, API_URL, 'abc');
    expect(ok).toBe(false);
  });
});

describe('completarTarea', () => {
  test('llama PUT al endpoint completar', async () => {
    const fetchMock = fakeFetchOk({});
    const ok = await completarTarea(fetchMock, API_URL, 'id-1');
    expect(ok).toBe(true);
    expect(fetchMock).toHaveBeenCalledWith(
      `${API_URL}/tareas/id-1/completar`,
      expect.objectContaining({ method: 'PUT' })
    );
  });
  test('devuelve false si falla', async () => {
    const fetchMock = fakeFetchError();
    expect(await completarTarea(fetchMock, API_URL, 'x')).toBe(false);
  });
});

describe('buscarTareas', () => {
  test('llama al endpoint con query URL-encoded', async () => {
    const fetchMock = fakeFetchOk({ tareas: [], total: 0 });
    await buscarTareas(fetchMock, API_URL, 'con espacio');
    expect(fetchMock).toHaveBeenCalledWith(
      `${API_URL}/tareas/buscar?q=con%20espacio`
    );
  });
  test('rechaza query vacío', async () => {
    const fetchMock = fakeFetchOk({});
    await expect(buscarTareas(fetchMock, API_URL, '')).rejects.toThrow('Query vacío');
    await expect(buscarTareas(fetchMock, API_URL, '   ')).rejects.toThrow('Query vacío');
  });
  test('tira error si response no ok', async () => {
    const fetchMock = fakeFetchError();
    await expect(buscarTareas(fetchMock, API_URL, 'x')).rejects.toThrow('Error de búsqueda');
  });
});
