import request from './request'

export function listCouponTemplates(params) {
  return request.get('/coupons/templates', { params })
}

export function getCouponTemplate(id) {
  return request.get('/coupons/templates/' + id)
}

export function createCouponTemplate(data) {
  return request.post('/coupons/templates', data)
}

export function updateCouponTemplate(id, data) {
  return request.put('/coupons/templates/' + id, data)
}

export function receiveCoupon(templateId) {
  return request.post('/coupons/templates/' + templateId + '/receive')
}

export function grantCouponToUsers(data) {
  return request.post('/coupons/grant', data)
}

export function listMyCoupons(status) {
  return request.get('/coupons/my', { params: { status } })
}

export function listAvailableCoupons(serviceId) {
  return request.get('/coupons/available', { params: { service_id: serviceId } })
}

export function calculateCoupon(data) {
  return request.post('/coupons/calculate', data)
}

export function listRedeemLogs(params) {
  return request.get('/coupons/redeem-logs', { params })
}
