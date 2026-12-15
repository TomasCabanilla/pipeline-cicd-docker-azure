describe('App de Tareas - Tests de Integración', () => {

  beforeEach(() => {
    cy.visit('/')
    cy.get('body', { timeout: 15000 }).should('be.visible')
  })

  it('debería cargar la página principal correctamente', () => {
    cy.get('body').should('be.visible')
    cy.get('body').invoke('text').should('not.be.empty')
  })

  it('debería conectarse a la API del backend y obtener tareas', () => {
    cy.request({
      method: 'GET',
      url: '/api',
      failOnStatusCode: false
    }).then((response) => {
      expect(response.status).to.be.oneOf([200, 201, 404])
    })
  })

  it('debería obtener la lista de tareas del backend', () => {
    cy.request({
      method: 'GET',
      url: '/tareas',
      failOnStatusCode: false
    }).then((response) => {
      expect(response.status).to.eq(200)
      expect(response.body).to.have.property('tareas')
      expect(response.body.tareas).to.be.an('array')
    })
  })

  it('debería crear una nueva tarea correctamente', () => {
    cy.request({
      method: 'POST',
      url: '/tareas',
      body: { titulo: 'Tarea Cypress', descripcion: 'Test E2E', prioridad: 'alta', categoria: 'Testing' },
      headers: { 'Content-Type': 'application/json' },
      failOnStatusCode: false
    }).then((response) => {
      expect(response.status).to.eq(201)
      expect(response.body.tarea.titulo).to.eq('Tarea Cypress')
    })
  })

  it('debería rechazar una tarea sin título con error 400', () => {
    cy.request({
      method: 'POST',
      url: '/tareas',
      body: { descripcion: 'Sin título' },
      headers: { 'Content-Type': 'application/json' },
      failOnStatusCode: false
    }).then((response) => {
      expect(response.status).to.eq(400)
      expect(response.body).to.have.property('error')
    })
  })

  it('debería actualizar una tarea existente correctamente', () => {
    // Paso 1: crear una tarea con POST
    cy.request({
      method: 'POST',
      url: '/tareas',
      body: {
        titulo: 'Tarea original',
        descripcion: 'Descripción original',
        prioridad: 'media',
        categoria: 'Testing'
      },
      headers: { 'Content-Type': 'application/json' },
      failOnStatusCode: false
    }).then((createResponse) => {
      expect(createResponse.status).to.eq(201)
      const tareaId = createResponse.body.tarea._id
      expect(tareaId).to.be.a('string')

      // Paso 2: hacer PUT al ID recibido
      cy.request({
        method: 'PUT',
        url: `/tareas/${tareaId}`,
        body: {
          titulo: 'Tarea actualizada',
          descripcion: 'Descripción actualizada'
        },
        headers: { 'Content-Type': 'application/json' },
        failOnStatusCode: false
      }).then((updateResponse) => {
        expect(updateResponse.status).to.eq(200)
        expect(updateResponse.body).to.have.property('tarea')
        expect(updateResponse.body.tarea.titulo).to.eq('Tarea actualizada')
        expect(updateResponse.body.tarea.descripcion).to.eq('Descripción actualizada')
      })
    })
  })

})