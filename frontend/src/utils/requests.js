// Human-readable description of a change waiting for approval (RF-4).
import { formatSlot } from './dates.js'

export function describeRequest(request, myId) {
  const author = request.requested_by.id === myId ? 'Propones' : `${request.requested_by.name} propone`
  const isMine = request.target_owner.id === myId
  const whose = isMine ? 'tu turno' : `el turno de ${request.target_owner.name}`
  const forWhom = isMine ? 'para ti' : `para ${request.target_owner.name}`
  const proposed = request.proposed_start ? formatSlot(request.proposed_start, request.proposed_end) : ''
  const current = request.current_start ? `(${formatSlot(request.current_start, request.current_end)})` : '(ya no existe)'

  if (request.action === 'create') return `${author} un turno ${forWhom}: ${proposed}`
  if (request.action === 'update') return `${author} cambiar ${whose} ${current} a ${proposed}`
  return `${author} eliminar ${whose} ${current}`
}

const RESULT_MESSAGES = {
  approved: 'Cambio aprobado.',
  rejected: 'Cambio rechazado.',
  withdrawn: 'Propuesta retirada.',
}

export function describeResult(request) {
  if (request.status === 'auto_rejected') return `No se ha podido aplicar: ${request.reason}`
  return RESULT_MESSAGES[request.status] ?? ''
}
