<template>
  <div>
    <h2>我的优惠券</h2>

    <el-tabs v-model="activeTab" @tab-change="loadMyCoupons">
      <el-tab-pane label="可领取优惠券" name="available">
        <el-row :gutter="20" style="margin-top: 12px">
          <el-col :span="8" v-for="t in availableTemplates" :key="t.id">
            <el-card style="margin-bottom: 16px; border-radius: 8px">
              <div style="display: flex; align-items: center; justify-content: space-between">
                <div>
                  <div style="font-size: 16px; font-weight: bold">{{ t.name }}</div>
                  <div v-if="t.coupon_type === 'fixed'" style="color: #f56c6c; font-size: 22px; margin-top: 8px">
                    ¥{{ t.discount_value }}
                    <span style="font-size: 12px; color: #999">满{{ t.min_amount }}可用</span>
                  </div>
                  <div v-else style="color: #f56c6c; font-size: 22px; margin-top: 8px">
                    {{ t.discount_rate }}折
                  </div>
                  <div style="color: #999; font-size: 12px; margin-top: 8px">
                    适用：{{ scopeLabel(t.scope_type) }}
                  </div>
                  <div style="color: #999; font-size: 12px">
                    {{ formatDate(t.valid_start) }} 至 {{ formatDate(t.valid_end) }}
                  </div>
                </div>
                <el-button type="primary" @click="receive(t.id)" :loading="receivingId === t.id">
                  领取
                </el-button>
              </div>
              <div v-if="t.description" style="color: #666; font-size: 12px; margin-top: 8px; border-top: 1px solid #eee; padding-top: 8px">
                {{ t.description }}
              </div>
            </el-card>
          </el-col>
        </el-row>
        <el-empty v-if="!availableTemplates.length" description="暂无可领取的优惠券" />
      </el-tab-pane>

      <el-tab-pane label="未使用" name="unused">
        <el-row :gutter="20" style="margin-top: 12px">
          <el-col :span="8" v-for="c in myCoupons.filter(x => x.status === 'unused')" :key="c.id">
            <el-card style="margin-bottom: 16px; border-radius: 8px; background: linear-gradient(135deg, #fff5f5 0%, #fff 100%)">
              <div style="display: flex; align-items: center; justify-content: space-between">
                <div>
                  <div style="font-size: 16px; font-weight: bold">{{ c.template?.name }}</div>
                  <div v-if="c.template?.coupon_type === 'fixed'" style="color: #f56c6c; font-size: 22px; margin-top: 8px">
                    ¥{{ c.template?.discount_value }}
                    <span style="font-size: 12px; color: #999">满{{ c.template?.min_amount }}可用</span>
                  </div>
                  <div v-else style="color: #f56c6c; font-size: 22px; margin-top: 8px">
                    {{ c.template?.discount_rate }}折
                  </div>
                  <div style="color: #999; font-size: 12px; margin-top: 8px">
                    适用：{{ scopeLabel(c.template?.scope_type) }}
                  </div>
                  <div style="color: #999; font-size: 12px">
                    有效期至：{{ formatDate(c.expired_at) }}
                  </div>
                </div>
                <el-tag type="success">未使用</el-tag>
              </div>
              <div v-if="c.template?.description" style="color: #666; font-size: 12px; margin-top: 8px; border-top: 1px solid #eee; padding-top: 8px">
                {{ c.template?.description }}
              </div>
            </el-card>
          </el-col>
        </el-row>
        <el-empty v-if="!myCoupons.filter(x => x.status === 'unused').length" description="暂无未使用的优惠券" />
      </el-tab-pane>

      <el-tab-pane label="已使用" name="used">
        <el-row :gutter="20" style="margin-top: 12px">
          <el-col :span="8" v-for="c in myCoupons.filter(x => x.status === 'used')" :key="c.id">
            <el-card style="margin-bottom: 16px; border-radius: 8px; opacity: 0.7">
              <div style="display: flex; align-items: center; justify-content: space-between">
                <div>
                  <div style="font-size: 16px; font-weight: bold">{{ c.template?.name }}</div>
                  <div v-if="c.template?.coupon_type === 'fixed'" style="color: #999; font-size: 22px; margin-top: 8px">
                    ¥{{ c.template?.discount_value }}
                  </div>
                  <div v-else style="color: #999; font-size: 22px; margin-top: 8px">
                    {{ c.template?.discount_rate }}折
                  </div>
                  <div style="color: #999; font-size: 12px; margin-top: 8px">
                    使用时间：{{ formatDate(c.used_at) }}
                  </div>
                </div>
                <el-tag>已使用</el-tag>
              </div>
            </el-card>
          </el-col>
        </el-row>
        <el-empty v-if="!myCoupons.filter(x => x.status === 'used').length" description="暂无已使用的优惠券" />
      </el-tab-pane>

      <el-tab-pane label="已过期" name="expired">
        <el-row :gutter="20" style="margin-top: 12px">
          <el-col :span="8" v-for="c in myCoupons.filter(x => x.status === 'expired')" :key="c.id">
            <el-card style="margin-bottom: 16px; border-radius: 8px; opacity: 0.5">
              <div style="display: flex; align-items: center; justify-content: space-between">
                <div>
                  <div style="font-size: 16px; font-weight: bold">{{ c.template?.name }}</div>
                  <div v-if="c.template?.coupon_type === 'fixed'" style="color: #999; font-size: 22px; margin-top: 8px">
                    ¥{{ c.template?.discount_value }}
                  </div>
                  <div v-else style="color: #999; font-size: 22px; margin-top: 8px">
                    {{ c.template?.discount_rate }}折
                  </div>
                  <div style="color: #999; font-size: 12px; margin-top: 8px">
                    过期时间：{{ formatDate(c.expired_at) }}
                  </div>
                </div>
                <el-tag type="info">已过期</el-tag>
              </div>
            </el-card>
          </el-col>
        </el-row>
        <el-empty v-if="!myCoupons.filter(x => x.status === 'expired').length" description="暂无已过期的优惠券" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as couponApi from '../../api/coupon'
import { ElMessage } from 'element-plus'

const activeTab = ref('available')
const availableTemplates = ref([])
const myCoupons = ref([])
const receivingId = ref(null)

onMounted(async () => {
  await loadAll()
})

async function loadAll() {
  await loadAvailableTemplates()
  await loadMyCoupons()
}

async function loadAvailableTemplates() {
  try {
    const list = await couponApi.listCouponTemplates({ is_active: true })
    const now = new Date()
    availableTemplates.value = list.filter(t => {
      const start = new Date(t.valid_start)
      const end = new Date(t.valid_end)
      return now >= start && now <= end
    })
  } catch (e) {
    availableTemplates.value = []
  }
}

async function loadMyCoupons() {
  try {
    myCoupons.value = await couponApi.listMyCoupons()
  } catch (e) {
    myCoupons.value = []
  }
}

function scopeLabel(t) {
  const m = { all: '全部服务', category: '指定分类', service: '指定服务' }
  return m[t] || t
}

function formatDate(d) {
  if (!d) return ''
  return new Date(d).toLocaleString('zh-CN', { hour12: false }).slice(0, 10)
}

async function receive(templateId) {
  receivingId.value = templateId
  try {
    await couponApi.receiveCoupon(templateId)
    ElMessage.success('领取成功')
    await loadAll()
  } catch (e) {
    // error handled by interceptor
  } finally {
    receivingId.value = null
  }
}
</script>
