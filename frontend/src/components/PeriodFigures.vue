<script setup>
import { computed } from 'vue'
import { useAuth } from '../composables/useAuth.js'
import { formatEuros, formatKm, formatLiters, formatNumber } from '../utils/format.js'

// Presents the figures the backend computed for a period (open or settled).
const props = defineProps({
  period: { type: Object, required: true },
})

const auth = useAuth()

const consumption = computed(() =>
  props.period.consumption_l_100km == null
    ? 'Sin datos suficientes' // CA-8.2
    : `${formatNumber(props.period.consumption_l_100km, 1)} L/100 km`,
)
</script>

<template>
  <div class="figures">
    <dl class="stats">
      <div class="stat">
        <dt>Gasto total</dt>
        <dd>{{ formatEuros(period.total_amount) }}</dd>
      </div>
      <div class="stat">
        <dt>Consumo medio</dt>
        <dd data-test="consumption">{{ consumption }}</dd>
      </div>
      <div class="stat">
        <dt>Km recorridos</dt>
        <dd>{{ formatKm(period.total_km) }}</dd>
      </div>
      <div class="stat">
        <dt>Litros</dt>
        <dd>{{ formatLiters(period.total_liters) }}</dd>
      </div>
    </dl>

    <div class="table-scroll">
      <table class="split">
        <thead>
          <tr>
            <th scope="col">Persona</th>
            <th scope="col">Km</th>
            <th scope="col">Ha pagado</th>
            <th scope="col">Le toca</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="member in period.members"
            :key="member.id"
            :class="`person-${auth.memberIndex(member.id)}`"
            data-test="member-row"
          >
            <th scope="row">{{ member.name }}</th>
            <td>{{ formatKm(period.km_by_user[member.id] ?? 0) }}</td>
            <td>{{ formatEuros(period.paid_by_user[member.id] ?? 0) }}</td>
            <td>{{ formatEuros(period.share_by_user[member.id] ?? 0) }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <p class="balance" data-test="balance">{{ period.balance.text }}</p>
  </div>
</template>
