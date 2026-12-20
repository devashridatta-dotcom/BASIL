import * as React from 'react'
import {
  Alert, Button, Form, FormGroup, FormSelect, FormSelectOption,
  Flex, FlexItem, Modal, ModalVariant, TextInput, Title
} from '@patternfly/react-core'
import { useAuth } from '@app/User/AuthProvider'
import * as Constants from '@app/Constants/constants'

type Root = {
  id: number
  work_item_type: string
  work_item_id: number
  work_item_version: number | null
  version_mode: string
  order_index: number
  work_item: any
  available: boolean
}

export const ManageRootsModal: React.FunctionComponent<{
  api: any
  isOpen: boolean
  onClose: () => void
  loadMappingData: (mode: any) => void
  onRootsChanged: () => void
}> = ({ api, isOpen, onClose, loadMappingData, onRootsChanged }) => {
  const auth = useAuth()
  const [roots, setRoots] = React.useState<Root[]>([])
  const [workItemType, setWorkItemType] = React.useState('document')
  const [workItemId, setWorkItemId] = React.useState('')
  const [workItemVersion, setWorkItemVersion] = React.useState('latest')
  const [orderIndex, setOrderIndex] = React.useState('0')
  const [documentTitle, setDocumentTitle] = React.useState('')
  const [documentUrl, setDocumentUrl] = React.useState('')
  const [rootVersions, setRootVersions] = React.useState<Record<number, string>>({})
  const [message, setMessage] = React.useState('')
  const [isError, setIsError] = React.useState(false)
  const [loading, setLoading] = React.useState(false)

  const authQuery = `user-id=${encodeURIComponent(auth.userId)}&token=${encodeURIComponent(auth.token)}`
  const request = async (path: string, method = 'GET', body?: any) => {
    const response = await fetch(Constants.API_BASE_URL + path, {
      method,
      headers: Constants.JSON_HEADER,
      body: body ? JSON.stringify({ ...body, 'user-id': auth.userId, token: auth.token }) : undefined
    })
    const payload = await response.json().catch(() => ({}))
    if (!Constants.isHttpSuccessStatus(response.status)) {
      throw new Error(payload.message || payload.error || response.statusText)
    }
    return payload
  }

  const refresh = React.useCallback(async () => {
    if (!api?.id || !auth.isLogged()) return
    setLoading(true)
    try {
      const data = await request('/mapping/roots?api-id=' + api.id + '&' + authQuery)
      setRoots(Array.isArray(data) ? data : [])
      setIsError(false)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    } finally {
      setLoading(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [api?.id, auth.userId, auth.token])

  React.useEffect(() => {
    if (isOpen) refresh()
  }, [isOpen, refresh])

  const addRoot = async () => {
    setMessage('')
    const payload: any = {
      'api-id': api.id,
      'work-item-type': workItemType,
      'work-item-version': workItemVersion,
      'order-index': Number(orderIndex)
    }
    if (workItemType === 'document' && !workItemId.trim()) {
      payload.work-item = {
        title: documentTitle,
        description: 'Traceability root document',
        'document-type': 'file',
        'spdx-relation': '',
        url: documentUrl,
        section: '',
        offset: 0
      }
    } else {
      payload['work-item-id'] = Number(workItemId)
    }
    try {
      await request('/mapping/roots', 'POST', payload)
      setMessage('Traceability root added.')
      setIsError(false)
      setWorkItemId('')
      setDocumentTitle('')
      setDocumentUrl('')
      await refresh()
      onRootsChanged()
      loadMappingData(Constants.force_reload)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  const saveRoot = async (root: Root) => {
    try {
      await request('/mapping/roots', 'PUT', {
        'api-id': api.id,
        'root-id': root.id,
        'work-item-version': rootVersions[root.id] ?? (root.work_item_version ?? 'latest')
      })
      setMessage('Root revision setting updated.')
      setIsError(false)
      await refresh()
      onRootsChanged()
      loadMappingData(Constants.force_reload)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  const removeRoot = async (root: Root) => {
    try {
      await request('/mapping/roots', 'DELETE', { 'api-id': api.id, 'root-id': root.id })
      setMessage('Traceability root removed.')
      setIsError(false)
      await refresh()
      onRootsChanged()
      loadMappingData(Constants.force_reload)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  const loadRevisions = async () => {
    try {
      const data = await request(
        '/work-items/history?api-id=' + api.id + '&work_item_type=' +
        encodeURIComponent(workItemType) + '&id=' + encodeURIComponent(workItemId) + '&' + authQuery
      )
      setMessage('Available revisions: ' + (Array.isArray(data) ? data.map(x => x.version).join(', ') : 'none'))
      setIsError(false)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  if (!auth.isLogged()) return null

  return (
    <Modal variant={ModalVariant.large} title='Manage Traceability Roots'
      isOpen={isOpen} onClose={onClose}>
      <Title headingLevel='h3' size='lg'>Add a root work item</Title>
      <Form>
        <Flex alignItems={{ default: 'alignItemsFlexEnd' }} flexWrap={{ default: 'wrap' }}>
          <FlexItem>
            <FormGroup label='Work-item type' fieldId='traceability-root-type'>
              <FormSelect id='traceability-root-type' value={workItemType}
                onChange={(_event, value) => setWorkItemType(value)}>
                <FormSelectOption value='document' label='Document' />
                <FormSelectOption value='sw-requirement' label='Software requirement' />
                <FormSelectOption value='test-specification' label='Test specification' />
                <FormSelectOption value='test-case' label='Test case' />
                <FormSelectOption value='justification' label='Justification' />
              </FormSelect>
            </FormGroup>
          </FlexItem>
          <FlexItem>
            <FormGroup label='Existing work-item ID' fieldId='traceability-root-id'>
              <TextInput id='traceability-root-id' value={workItemId}
                onChange={(_event, value) => setWorkItemId(value)} />
            </FormGroup>
          </FlexItem>
          <FlexItem>
            <FormGroup label='Revision (latest or number)' fieldId='traceability-root-version'>
              <TextInput id='traceability-root-version' value={workItemVersion}
                onChange={(_event, value) => setWorkItemVersion(value)} />
            </FormGroup>
          </FlexItem>
          <FlexItem>
            <FormGroup label='Order' fieldId='traceability-root-order'>
              <TextInput id='traceability-root-order' value={orderIndex}
                onChange={(_event, value) => setOrderIndex(value)} />
            </FormGroup>
          </FlexItem>
          <FlexItem>
            <Button variant='secondary' onClick={loadRevisions}
              isDisabled={!workItemId.trim()}>List revisions</Button>
          </FlexItem>
          <FlexItem>
            <Button onClick={addRoot}
              isDisabled={!workItemId.trim() && !(workItemType === 'document' && documentTitle.trim() && documentUrl.trim())}>
              Add root
            </Button>
          </FlexItem>
        </Flex>
        {workItemType === 'document' && !workItemId.trim() && (
          <Flex>
            <FlexItem flex={{ default: 'flex_1' }}>
              <FormGroup label='New document title' fieldId='traceability-document-title'>
                <TextInput id='traceability-document-title' value={documentTitle}
                  onChange={(_event, value) => setDocumentTitle(value)} />
              </FormGroup>
            </FlexItem>
            <FlexItem flex={{ default: 'flex_2' }}>
              <FormGroup label='Document URL or uploaded-file path' fieldId='traceability-document-url'>
                <TextInput id='traceability-document-url' value={documentUrl}
                  onChange={(_event, value) => setDocumentUrl(value)} />
              </FormGroup>
            </FlexItem>
          </Flex>
        )}
      </Form>
      {message && <Alert isInline variant={isError ? 'danger' : 'success'} title={message} />}
      <Title headingLevel='h3' size='lg'>Configured roots</Title>
      {loading && <p>Loading roots…</p>}
      {!loading && roots.length === 0 && <p>No traceability roots have been configured.</p>}
      {roots.map(root => (
        <div key={root.id} className='pf-v5-u-py-md pf-v5-u-border-bottom'>
          <Flex alignItems={{ default: 'alignItemsCenter' }}>
            <FlexItem flex={{ default: 'flex_1' }}>
              <strong>#{root.id} · {root.work_item_type} #{root.work_item_id}</strong>
              <p>{root.available ? (root.work_item?.title || root.work_item?.description || '') : 'Referenced work item or revision is unavailable.'}</p>
              <small>Current selection: {root.version_mode === 'latest' ? 'Latest revision' : 'Pinned revision ' + root.work_item_version}</small>
            </FlexItem>
            <FlexItem>
              <TextInput aria-label={'Revision for root ' + root.id}
                value={rootVersions[root.id] ?? (root.work_item_version ?? 'latest')}
                onChange={(_event, value) => setRootVersions(prev => ({ ...prev, [root.id]: value }))} />
            </FlexItem>
            <FlexItem>
              <Button size='sm' variant='secondary' onClick={() => saveRoot(root)}>Save revision</Button>
            </FlexItem>
            <FlexItem>
              <Button size='sm' variant='danger' onClick={() => removeRoot(root)}>Remove</Button>
            </FlexItem>
          </Flex>
        </div>
      ))}
      <Flex justifyContent={{ default: 'justifyContentFlexEnd' }}>
        <FlexItem><Button variant='primary' onClick={onClose}>Close</Button></FlexItem>
      </Flex>
    </Modal>
  )
}
