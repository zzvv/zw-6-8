<template>
  <div>
    <h2>服务详情</h2>
    <el-row :gutter="20">
      <el-col :span="8" v-for="svc in services" :key="svc.id">
        <el-card style="margin-bottom: 20px">
          <div style="font-size: 16px; font-weight: bold">{{ svc.name }}</div>
          <div style="color: #666; margin-top: 8px">{{ svc.description }}</div>
          <div style="color: #f56c6c; font-size: 20px; margin-top: 12px">
            ¥{{ svc.price }}/{{ svc.unit }}
          </div>
          <div style="margin-top: 12px">
            <el-button type="primary" @click="openOrder(svc)">立即预约</el-button>
            <el-button @click="loadAvailableCoupons(svc.id)" style="margin-left: 8px">查可用券</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="dialogVisible" title="预约服务" width="480px" @open="onDialogOpen">
      <el-form :model="form" label-width="80px">
        <el-form-item label="服务">
          <span>{{ currentSvc?.name }}</span>
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="form.address" />
        </el-form-item>
        <el-form-item label="联系人">
          <el-input v-model="form.contact_name" />
        </el-form-item>
        <el-form-item label="电话">
          <el-input v-model="form.contact_phone" />
        </el-form-item>
        <el-form-item label="服务时间">
          <el-date-picker v-model="form.service_date" type="datetime" style="width: 100%" />
        </el-form-item>
        <el-form-item label="选择优惠券">
          <el-select
            v-model="form.user_coupon_id"
            style="width: 100%"
            placeholder="请选择优惠券（可选）"
            clearable
            @change="onCouponChange"
          >
            <el-option :value="null" label="不使用优惠券" />
            <el-option
              v-for="c in availableCoupons"
              :key="c.id"
              :value="c.id"
              :label="couponLabel(c)"
            />
          </el-select>
          <div v-if="couponError" style="color: #f56c6c; font-size: 12px; margin-top: 4px">
            {{ couponError }}
          </div>
        </el-form-item>
        <el-form-item label="价格明细">
          <div style="width: 100%">
            <div style="display: flex; justify-content: space-between; padding: 4px 0">
              <span style="color: #666">服务原价</span>
              <span>¥{{ originalAmount }}</span>
            </div>
            <div v-if="discountAmount > 0" style="display: flex; justify-content: space-between; padding: 4px 0">
              <span style="color: #67c23a">优惠减免</span>
              <span style="color: #67c23a">-¥{{ discountAmount }}</span>
            </div>
            <el-divider style="margin: 8px 0" />
            <div style="display: flex; justify-content: space-between; padding: 4px 0; font-size: 16px">
              <span style="font-weight: bold">实付金额</span>
              <span style="color: #f56c6c; font-weight: bold; font-size: 20px">¥{{ finalAmount }}</span>
            </div>
          </div>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitOrder" :loading="submitting">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import request from '../../api/request'
import * as couponApi from '../../api/coupon'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const services = ref([])
const dialogVisible = ref(false)
const currentSvc = ref(null)
const form = ref({
  address: '',
  contact_name: '',
  contact_phone: '',
  service_date: '',
  remark: '',
  user_coupon_id: null
})
const availableCoupons = ref([])
const originalAmount = ref(0)
const discountAmount = ref(0)
const finalAmount = ref(0)
const couponError = ref('')
const submitting = ref(false)

onMounted(async () => {
  services.value = await request.get('/services/categories/' + route.params.id + '/services')
})

async function openOrder(svc) {
  currentSvc.value = svc
  form.value = {
    address: '',
    contact_name: '',
    contact_phone: '',
    service_date: '',
    remark: '',
    user_coupon_id: null
  }
  originalAmount.value = Number(svc.price)
  discountAmount.value = 0
  finalAmount.value = Number(svc.price)
  couponError.value = ''
  dialogVisible.value = true
}

async function onDialogOpen() {
  if (currentSvc.value) {
    await loadAvailableCoupons(currentSvc.value.id)
  }
}

async function loadAvailableCoupons(serviceId) {
  try {
    availableCoupons.value = await couponApi.listAvailableCoupons(serviceId)
    ElMessage.success(`找到 ${availableCoupons.value.length} 张可用优惠券`)
  } catch (e) {
    availableCoupons.value = []
  }
}

function couponLabel(c) {
  const t = c.template
  if (!t) return ''
  if (t.coupon_type === 'fixed') {
    return `【满减】满${t.min_amount}减${t.discount_value} - ${t.name}`
  } else {
    return `【折扣】${t.discount_rate}折 - ${t.name}`
  }
}

async function onCouponChange() {
  couponError.value = ''
  if (!form.value.user_coupon_id) {
    discountAmount.value = 0
    finalAmount.value = originalAmount.value
    return
  }
  try {
    const res = await couponApi.calculateCoupon({
      service_id: currentSvc.value.id,
      user_coupon_id: form.value.user_coupon_id
    })
    originalAmount.value = Number(res.original_amount)
    discountAmount.value = Number(res.discount_amount)
    finalAmount.value = Number(res.final_amount)
  } catch (e) {
    const msg = e.response?.data?.detail || '优惠券不可用'
    couponError.value = msg
    form.value.user_coupon_id = null
    discountAmount.value = 0
    finalAmount.value = originalAmount.value
  }
}

async function submitOrder() {
  if (!form.value.address) return ElMessage.warning('请填写地址')
  if (!form.value.service_date) return ElMessage.warning('请选择服务时间')
  submitting.value = true
  try {
    await request.post('/orders', {
      service_id: currentSvc.value.id,
      address: form.value.address,
      contact_name: form.value.contact_name,
      contact_phone: form.value.contact_phone,
      service_date: form.value.service_date,
      remark: form.value.remark,
      user_coupon_id: form.value.user_coupon_id || undefined
    })
    ElMessage.success('预约成功')
    dialogVisible.value = false
    router.push('/orders')
  } catch (e) {
    const msg = e.response?.data?.detail || '下单失败'
    ElMessage.error(msg)
  } finally {
    submitting.value = false
  }
}
</script>
