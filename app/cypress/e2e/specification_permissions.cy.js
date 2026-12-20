/// <reference types="cypress" />

import '../support/e2e.js'
import fixtures from '../fixtures/api.json'
import constants from '../fixtures/consts.json'

describe('Specification operation permissions', () => {
  it('authenticates owner operations and rejects legacy operations after roots are configured', () => {
    const component = {
      ...fixtures.first,
      api: 'Railway specification permissions ' + Date.now(),
      library: 'phase1-specification-permissions'
    }
    cy.login_admin()
    cy.get('#btn-add-sw-component').click()
    cy.fill_form_api('0', 'add', component, true, false)
    cy.get('#btn-modal-api-confirm').click()
    cy.filter_api_from_dashboard(component)
    cy.get(constants.api.table_listing_id).find('tbody tr').first().find('td').eq(1).invoke('text').then((id) => {
      const componentId = Number(id.trim())
      cy.get(constants.api.table_listing_id).find('tbody tr').first()
        .find('button[aria-label="kebab dropdown toggle"]').click()
      cy.get('#btn-menu-api-check-spec-' + componentId).click()
      const modal = '[aria-label="api check spec modal"]'
      cy.intercept('GET', '**/apis/check-specification?*').as('ownerCheck')
      cy.intercept('GET', '**/apis/fix-specification-warnings?*').as('ownerRepair')
      cy.get(modal).contains('button', 'Confirm').click()
      cy.wait('@ownerCheck').then(({ request, response }) => {
        const query = new URL(request.url).searchParams
        expect(query.has('user-id')).to.eq(true)
        expect(query.has('token')).to.eq(true)
        expect(response.statusCode).to.eq(200)
      })
      cy.get(modal).contains('button', 'Fix Warnings').should('not.be.disabled').click()
      cy.wait('@ownerRepair').its('response.statusCode').should('eq', 200)
      cy.wait('@ownerCheck').its('response.statusCode').should('eq', 200)
      cy.window().then((window) => cy.request({
        method: 'POST',
        url: constants.api_base_url + '/mapping/roots',
        log: false,
        body: {
          'user-id': window.localStorage.getItem('uId'),
          token: window.localStorage.getItem('uToken'),
          'api-id': componentId,
          'work-item-type': 'document',
          'work-item': {
            title: 'Explicit railway source', description: 'A configured document root',
            'document-type': 'file', 'spdx-relation': '', url: fixtures.first.raw_specification_url
          }
        }
      })).its('status').should('eq', 201)
      cy.get(modal).contains('button', 'Confirm').click()
      cy.wait('@ownerCheck').its('response.statusCode').should('eq', 409)
      cy.get(modal).should('contain.text', 'Root-scoped specification checking is not implemented')
      cy.get(modal).contains('button', 'Fix Warnings').click()
      cy.wait('@ownerRepair').its('response.statusCode').should('eq', 409)
      cy.get(modal).should('contain.text', 'Root-scoped specification repair is not implemented')
    })
  })
})
