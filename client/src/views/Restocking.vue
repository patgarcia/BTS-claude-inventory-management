<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budgetLabel') }}</h3>
        </div>
        <div class="budget-control">
          <input
            type="range"
            v-model.number="budget"
            :min="0"
            :max="maxBudget"
            :step="100"
            class="budget-slider"
          />
          <div class="budget-readout">{{ formatCurrency(budget) }}</div>
        </div>
        <p class="target-warehouse">
          {{ t('restocking.targetWarehouse', { warehouse: warehouseUsed }) }}
        </p>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.stats.budget') }}</div>
          <div class="stat-value">{{ formatCurrency(budget) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.stats.orderTotal') }}</div>
          <div class="stat-value">{{ formatCurrency(orderTotal) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.stats.itemCount') }}</div>
          <div class="stat-value">{{ recommendations.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.title') }} ({{ recommendations.length }})</h3>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          {{ t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.currentDemand') }}</th>
                <th>{{ t('restocking.table.forecastedDemand') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rec in recommendations" :key="rec.item_sku">
                <td><strong>{{ rec.item_sku }}</strong></td>
                <td>{{ rec.item_name }}</td>
                <td>
                  <span :class="['badge', rec.trend]">
                    {{ t(`trends.${rec.trend}`) }}
                  </span>
                </td>
                <td>{{ rec.current_demand }}</td>
                <td>{{ rec.forecasted_demand }}</td>
                <td><strong>{{ rec.recommended_quantity }}</strong></td>
                <td>{{ formatCurrency(rec.unit_cost) }}</td>
                <td>{{ formatCurrency(rec.line_total) }}</td>
                <td>{{ rec.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="place-order-row">
          <button
            class="place-order-btn"
            :disabled="recommendations.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
          <div v-if="submitSuccess" class="submit-success">{{ submitSuccess }}</div>
          <div v-if="submitError" class="submit-error">{{ submitError }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

const trendPriority = { increasing: 0, stable: 1, decreasing: 2 }

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(0)
    const submitting = ref(false)
    const submitSuccess = ref(null)
    const submitError = ref(null)

    const { selectedLocation } = useFilters()

    const warehouseUsed = computed(() => {
      return selectedLocation.value === 'all' ? 'San Francisco' : selectedLocation.value
    })

    const rankedForecasts = computed(() => {
      return [...forecasts.value].sort((a, b) => {
        const pDiff = trendPriority[a.trend] - trendPriority[b.trend]
        if (pDiff !== 0) return pDiff
        const growthA = a.forecasted_demand - a.current_demand
        const growthB = b.forecasted_demand - b.current_demand
        return growthB - growthA
      })
    })

    const maxBudget = computed(() => {
      const total = rankedForecasts.value.reduce((sum, f) => {
        const growth = Math.max(f.forecasted_demand - f.current_demand, 0)
        return sum + growth * f.unit_cost
      }, 0)
      return Math.ceil(total / 1000) * 1000
    })

    const recommendations = computed(() => {
      let remaining = budget.value
      const result = []
      for (const item of rankedForecasts.value) {
        const growth = item.forecasted_demand - item.current_demand
        const desired = Math.max(growth, 0)
        if (desired === 0) continue
        const fullCost = desired * item.unit_cost
        let quantity
        if (fullCost <= remaining) {
          quantity = desired
          remaining -= fullCost
        } else {
          quantity = Math.floor(remaining / item.unit_cost)
          remaining -= quantity * item.unit_cost
        }
        if (quantity > 0) {
          result.push({ ...item, recommended_quantity: quantity, line_total: quantity * item.unit_cost })
        }
      }
      return result
    })

    const orderTotal = computed(() => recommendations.value.reduce((s, r) => s + r.line_total, 0))

    const formatCurrency = (value) => {
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      const currency = currentLocale.value === 'ja' ? 'JPY' : 'USD'
      return value.toLocaleString(locale, { style: 'currency', currency })
    }

    const loadForecasts = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
      } finally {
        loading.value = false
      }
    }

    const formatDate = (dateString) => {
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return new Date(dateString).toLocaleDateString(locale, {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    const placeOrder = async () => {
      submitting.value = true
      submitSuccess.value = null
      submitError.value = null
      try {
        const payload = {
          warehouse: warehouseUsed.value,
          items: recommendations.value.map(r => ({
            sku: r.item_sku,
            name: r.item_name,
            quantity: r.recommended_quantity,
            unit_cost: r.unit_cost,
            lead_time_days: r.lead_time_days
          }))
        }
        const order = await api.submitRestockingOrder(payload)
        submitSuccess.value = t('restocking.success', {
          orderNumber: order.order_number,
          date: formatDate(order.expected_delivery)
        })
      } catch (err) {
        submitError.value = t('restocking.errorMessage') + ': ' + err.message
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t,
      loading,
      error,
      budget,
      maxBudget,
      recommendations,
      orderTotal,
      warehouseUsed,
      submitting,
      submitSuccess,
      submitError,
      formatCurrency,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-control {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-2) 0 var(--space-4);
}

.budget-slider {
  flex: 1;
  accent-color: var(--accent);
}

.budget-readout {
  min-width: 140px;
  text-align: right;
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--gray-900);
}

.target-warehouse {
  color: var(--gray-500);
  font-size: 0.875rem;
  padding-top: var(--space-2);
  border-top: 1px solid var(--gray-100);
}

.empty-state {
  text-align: center;
  padding: var(--space-8) var(--space-6);
  color: var(--gray-500);
  font-size: 0.938rem;
}

.place-order-row {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  margin-top: var(--space-4);
  padding-top: var(--space-4);
  border-top: 1px solid var(--gray-200);
}

.place-order-btn {
  padding: var(--space-3) var(--space-6);
  background: var(--accent);
  color: white;
  border: none;
  border-radius: var(--radius-md);
  font-weight: 600;
  font-size: 0.938rem;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--accent-hover);
}

.place-order-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.submit-success {
  color: var(--success-text);
  font-size: 0.875rem;
  font-weight: 500;
}

.submit-error {
  color: var(--danger-text);
  font-size: 0.875rem;
  font-weight: 500;
}
</style>
