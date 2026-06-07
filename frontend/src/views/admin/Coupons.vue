<template>
  <div>
    <h2>优惠券管理</h2>
    <el-button type="primary" @click="openCreate()" style="margin-bottom: 16px">创建优惠券</el-button>
    <el-button @click="openGrant()" style="margin-bottom: 16px; margin-left: 8px">批量发放</el-button>

    <el-table :data="templates" border>
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="name" label="名称" width="140" />
      <el-table-column label="类型" width="100">
        <template #default="{ row }">
          <el-tag :type="row.coupon_type === 'fixed' ? 'success' : 'warning'">
            {{ row.coupon_type === 'fixed' ? '满减券' : '折扣券' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="优惠" width="120">
        <template #default="{ row }">
          <span v-if="row.coupon_type === 'fixed'" style="color: #f56c6c; font-weight: bold">
            满{{ row.min_amount }}减{{ row.discount_value }}
          </span>
          <span v-else style="color: #f56c6c; font-weight: bold">
            {{ row.discount_rate }}折
          </span>
        </template>
      </el-table-column>
      <el-table-column label="适用范围" width="120">
        <template #default="{ row }">
          {{ scopeLabel(row.scope_type) }}
        </template>
      </el-table-column>
      <el-table-column label="发行/已领" width="100">
        <template #default="{ row }">
          {{ row.issued_quantity }}/{{ row.total_quantity || '不限' }}
        </template>
      </el-table-column>
      <el-table-column prop="per_user_limit" label="每人限领" width="90" />
      <el-table-column label="有效期" width="260">
        <template #default="{ row }">
          {{ formatDate(row.valid_start) }} ~ {{ formatDate(row.valid_end) }}
        </template>
      </el-table-column>
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'">
            {{ row.is_active ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="createDialogVisible" :title="isEdit ? '编辑优惠券' : '创建优惠券'" width="560px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="名称" required>
          <el-input v-model="form.name" placeholder="如：新用户立减券" />
        </el-form-item>
        <el-form-item label="类型" required>
          <el-radio-group v-model="form.coupon_type">
            <el-radio value="fixed">满减券</el-radio>
            <el-radio value="discount">折扣券</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="最低消费" required>
          <el-input-number v-model="form.min_amount" :precision="2" :min="0" />
          <span style="margin-left: 8px; color: #999">元</span>
        </el-form-item>
        <el-form-item v-if="form.coupon_type === 'fixed'" label="优惠金额" required>
          <el-input-number v-model="form.discount_value" :precision="2" :min="0" />
          <span style="margin-left: 8px; color: #999">元</span>
        </el-form-item>
        <el-form-item v-else label="折扣比例" required>
          <el-input-number v-model="form.discount_rate" :precision="1" :min="0.1" :max="9.9" :step="0.1" />
          <span style="margin-left: 8px; color: #999">折（如 8.5 表示 85折）</span>
        </el-form-item>
        <el-form-item label="适用范围">
          <el-radio-group v-model="form.scope_type">
            <el-radio value="all">全部服务</el-radio>
            <el-radio value="category">指定分类</el-radio>
            <el-radio value="service">指定服务</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="form.scope_type === 'category'" label="选择分类">
          <el-select v-model="form.scope_value" multiple style="width: 100%">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.scope_type === 'service'" label="选择服务">
          <el-select v-model="form.scope_value" multiple style="width: 100%" filterable>
            <el-option v-for="s in services" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="发行总量">
          <el-input-number v-model="form.total_quantity" :min="0" />
          <span style="margin-left: 8px; color: #999">0 表示不限</span>
        </el-form-item>
        <el-form-item label="每人限领">
          <el-input-number v-model="form.per_user_limit" :min="0" />
          <span style="margin-left: 8px; color: #999">0 表示不限</span>
        </el-form-item>
        <el-form-item label="有效期" required>
          <el-date-picker
            v-model="form.dateRange"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始时间"
            end-placeholder="结束时间"
            style="width: 100%"
            value-format="YYYY-MM-DDTHH:mm:ss"
          />
        </el-form-item>
        <el-form-item v-if="isEdit" label="状态">
          <el-switch v-model="form.is_active" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitTemplate">确认</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="grantDialogVisible" title="批量发放优惠券" width="480px">
      <el-form :model="grantForm" label-width="100px">
        <el-form-item label="选择优惠券" required>
          <el-select v-model="grantForm.coupon_template_id" style="width: 100%">
            <el-option v-for="t in templates" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="发放对象" required>
          <el-select v-model="grantForm.user_ids" multiple filterable style="width: 100%" placeholder="搜索并选择用户">
            <el-option v-for="u in users" :key="u.id" :label="`${u.username} - ${u.real_name || ''}`" :value="u.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="grantDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitGrant">确认发放</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import request from '../../api/request'
import * as couponApi from '../../api/coupon'
import { ElMessage } from 'element-plus'

const templates = ref([])
const categories = ref([])
const services = ref([])
const users = ref([])

const createDialogVisible = ref(false)
const isEdit = ref(false)
const form = ref({
  id: null,
  name: '',
  coupon_type: 'fixed',
  discount_value: 0,
  discount_rate: 9,
  min_amount: 0,
  scope_type: 'all',
  scope_value: [],
  total_quantity: 0,
  per_user_limit: 1,
  dateRange: [],
  valid_start: '',
  valid_end: '',
  is_active: true,
  description: ''
})

const grantDialogVisible = ref(false)
const grantForm = ref({ coupon_template_id: null, user_ids: [] })

onMounted(async () => {
  await loadData()
})

async function loadData() {
  templates.value = await couponApi.listCouponTemplates()
  categories.value = await request.get('/services/categories')
  services.value = await request.get('/services/search')
  users.value = await request.get('/admin/users', { params: { role: 'customer' } })
}

function scopeLabel(t) {
  const m = { all: '全部服务', category: '指定分类', service: '指定服务' }
  return m[t] || t
}

function formatDate(d) {
  if (!d) return ''
  return new Date(d).toLocaleString('zh-CN', { hour12: false })
}

function openCreate() {
  isEdit.value = false
  form.value = {
    id: null,
    name: '',
    coupon_type: 'fixed',
    discount_value: 0,
    discount_rate: 9,
    min_amount: 0,
    scope_type: 'all',
    scope_value: [],
    total_quantity: 0,
    per_user_limit: 1,
    dateRange: [],
    valid_start: '',
    valid_end: '',
    is_active: true,
    description: ''
  }
  createDialogVisible.value = true
}

function openEdit(row) {
  isEdit.value = true
  form.value = {
    ...row,
    dateRange: [row.valid_start, row.valid_end],
    scope_value: row.scope_value || []
  }
  createDialogVisible.value = true
}

async function submitTemplate() {
  if (!form.value.name) return ElMessage.warning('请输入名称')
  if (!form.value.dateRange || form.value.dateRange.length !== 2) {
    return ElMessage.warning('请选择有效期')
  }
  if (form.value.coupon_type === 'fixed' && !form.value.discount_value) {
    return ElMessage.warning('请设置优惠金额')
  }
  if (form.value.coupon_type === 'discount' && !form.value.discount_rate) {
    return ElMessage.warning('请设置折扣比例')
  }
  const payload = {
    ...form.value,
    valid_start: form.value.dateRange[0],
    valid_end: form.value.dateRange[1]
  }
  if (isEdit.value) {
    await couponApi.updateCouponTemplate(form.value.id, payload)
  } else {
    await couponApi.createCouponTemplate(payload)
  }
  ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
  createDialogVisible.value = false
  await loadData()
}

function openGrant() {
  grantForm.value = { coupon_template_id: templates.value[0]?.id, user_ids: [] }
  grantDialogVisible.value = true
}

async function submitGrant() {
  if (!grantForm.value.coupon_template_id) return ElMessage.warning('请选择优惠券')
  if (!grantForm.value.user_ids.length) return ElMessage.warning('请选择发放对象')
  const res = await couponApi.grantCouponToUsers(grantForm.value)
  ElMessage.success(`发放完成：成功 ${res.success} / 共 ${res.total}`)
  grantDialogVisible.value = false
  await loadData()
}
</script>
