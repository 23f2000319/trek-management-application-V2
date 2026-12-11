<template>
  <div>
    <h4 class="mb-3">Trek Staff Dashboard</h4>
    <div v-if="message" class="alert alert-success py-2">{{ message }}</div>
    <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>

    <div v-if="editingTrek" class="card mb-3">
      <div class="card-header fw-semibold">Manage Assigned Trek: {{ editingTrek.name }}</div>
      <div class="card-body">
        <form @submit.prevent="saveTrekUpdate" class="row g-2">
          <div class="col-md-3">
            <label class="form-label small">Available Slots (Max {{ editingTrek.total_slots }})</label>
            <input v-model.number="editForm.available_slots" type="number" min="0" :max="editingTrek.total_slots" class="form-control" required />
          </div>
          <div class="col-md-3">
            <label class="form-label small">Status</label>
            <select v-model="editForm.status" class="form-select">
              <option>Open</option>
              <option>Started</option>
              <option>Closed</option>
              <option>Completed</option>
            </select>
          </div>
          <div class="col-md-6">
            <label class="form-label small">Instructions</label>
            <input v-model="editForm.instructions" class="form-control" />
          </div>
          <div class="col-12 mt-2">
            <button class="btn btn-primary btn-sm me-2">Save Changes</button>
            <button type="button" class="btn btn-secondary btn-sm" @click="editingTrek = null">Cancel</button>
          </div>
        </form>
      </div>
    </div>

    <div class="table-responsive mb-4">
      <table class="table table-bordered bg-white align-middle">
        <thead class="table-light">
          <tr>
            <th>Trek</th><th>Location</th><th>Dates</th><th>Slots</th><th>Registered</th><th>Status</th><th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="t in treks" :key="t.id">
            <td>{{ t.name }}</td>
            <td>{{ t.location }}</td>
            <td>{{ t.start_date }} to {{ t.end_date }}</td>
            <td>{{ t.available_slots }} / {{ t.total_slots }}</td>
            <td>{{ t.booked_count }}</td>
            <td><span class="badge bg-secondary">{{ t.status }}</span></td>
            <td class="text-nowrap">
              <button class="btn btn-sm btn-outline-primary me-1" @click="startEdit(t)">Manage</button>
              <button class="btn btn-sm btn-outline-info" @click="viewParticipants(t)">Participants</button>
            </td>
          </tr>
          <tr v-if="!treks.length"><td colspan="7" class="text-center text-muted">No treks assigned to you yet.</td></tr>
        </tbody>
      </table>
    </div>

    <div v-if="selectedTrek" class="card">
      <div class="card-header d-flex justify-content-between align-items-center">
        <span>Participants for: <strong>{{ selectedTrek.name }}</strong></span>
        <button class="btn btn-sm btn-outline-secondary" @click="selectedTrek = null">Close</button>
      </div>
      <div class="card-body p-0">
        <table class="table table-sm mb-0">
          <thead class="table-light"><tr><th>Booking ID</th><th>Name</th><th>Email</th><th>Status</th><th>Booked On</th></tr></thead>
          <tbody>
            <tr v-for="p in participants" :key="p.id">
              <td>{{ p.id }}</td>
              <td>{{ p.user_name }}</td>
              <td>{{ p.user_email }}</td>
              <td><span class="badge bg-secondary">{{ p.status }}</span></td>
              <td>{{ p.booking_date?.slice(0, 10) }}</td>
            </tr>
            <tr v-if="!participants.length"><td colspan="5" class="text-center text-muted py-2">No registered participants.</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from "vue";
import { apiFetch } from "/src/api.js";

const treks = ref([]);
const participants = ref([]);
const selectedTrek = ref(null);
const editingTrek = ref(null);
const editForm = reactive({ available_slots: 0, status: "Open", instructions: "" });
const message = ref("");
const error = ref("");

async function loadAssignedTreks() {
  try {
    const data = await apiFetch("/api/staff/treks");
    treks.value = data.treks;
  } catch (err) {
    error.value = err.message;
  }
}

function startEdit(t) {
  editingTrek.value = t;
  editForm.available_slots = t.available_slots;
  editForm.status = t.status;
  editForm.instructions = t.instructions || "";
  message.value = "";
  error.value = "";
}

async function saveTrekUpdate() {
  message.value = "";
  error.value = "";
  try {
    await apiFetch(`/api/staff/treks/${editingTrek.value.id}`, {
      method: "PUT",
      body: JSON.stringify(editForm),
    });
    message.value = `Updated trek "${editingTrek.value.name}".`;
    editingTrek.value = null;
    await loadAssignedTreks();
  } catch (err) {
    error.value = err.message;
  }
}

async function viewParticipants(t) {
  error.value = "";
  try {
    const data = await apiFetch(`/api/staff/treks/${t.id}/participants`);
    selectedTrek.value = data.trek;
    participants.value = data.participants;
  } catch (err) {
    error.value = err.message;
  }
}

onMounted(loadAssignedTreks);
</script>
