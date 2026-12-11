<template>
  <div>
    <h4 class="mb-3">Trekker Dashboard</h4>
    <div v-if="message" class="alert alert-success py-2">{{ message }}</div>
    <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>
    <div v-if="exportAlert" class="alert alert-info py-2">{{ exportAlert }}</div>

    <ul class="nav nav-tabs mb-3">
      <li class="nav-item">
        <button class="nav-link" :class="{ active: tab === 'browse' }" @click="tab = 'browse'">Browse Open Treks</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{ active: tab === 'bookings' }" @click="tab = 'bookings'">Bookings and History</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{ active: tab === 'profile' }" @click="tab = 'profile'">My Profile</button>
      </li>
    </ul>

    <!-- BROWSE TREKS -->
    <div v-if="tab === 'browse'">
      <div class="row g-2 mb-3">
        <div class="col-md-4"><input v-model="filters.q" @input="loadTreks" class="form-control" placeholder="Search trek name or location..." /></div>
        <div class="col-md-3"><input v-model="filters.location" @input="loadTreks" class="form-control" placeholder="Filter by location..." /></div>
        <div class="col-md-2">
          <select v-model="filters.difficulty" @change="loadTreks" class="form-select">
            <option value="">Any Difficulty</option>
            <option>Easy</option><option>Moderate</option><option>Hard</option>
          </select>
        </div>
        <div class="col-md-3"><input v-model="filters.max_duration" @input="loadTreks" type="number" min="1" class="form-control" placeholder="Max duration (days)" /></div>
      </div>
      <div v-if="cachedHit" class="small text-muted mb-2">Available Treks</div>

      <div class="row g-3">
        <div v-for="t in treks" :key="t.id" class="col-md-6 col-lg-4">
          <div class="card h-100 shadow-sm">
            <div class="card-body d-flex flex-column">
              <div class="d-flex justify-content-between align-items-start mb-2">
                <h5 class="card-title mb-0">{{ t.name }}</h5>
                <span class="badge bg-primary">{{ t.difficulty }}</span>
              </div>
              <p class="text-muted small mb-1">{{ t.location }} &bull; {{ t.duration_days }} day(s)</p>
              <p class="small mb-1"><strong>Dates:</strong> {{ t.start_date }} to {{ t.end_date }}</p>
              <p class="small mb-2">
                <strong>Slots:</strong> {{ t.available_slots }} / {{ t.total_slots }}
                &bull; <span class="badge bg-success">{{ t.status }}</span>
              </p>
              <p class="small text-secondary flex-grow-1">{{ t.instructions }}</p>
              <button
                class="btn btn-sm btn-primary mt-2"
                :disabled="t.status !== 'Open' || t.available_slots <= 0 || activeBookedTrekIds.has(t.id)"
                @click="bookTrek(t.id)"
              >
                {{ activeBookedTrekIds.has(t.id) ? 'Already Booked' : (t.available_slots <= 0 ? 'Full' : (t.status !== 'Open' ? 'Not Open' : 'Book Trek')) }}
              </button>
            </div>
          </div>
        </div>
        <div v-if="!treks.length" class="col-12 text-center text-muted py-4">No matching treks available.</div>
      </div>
    </div>

    <!-- BOOKINGS & HISTORY -->
    <div v-if="tab === 'bookings'">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <h6 class="mb-0">Trekking History</h6>
        <button class="btn btn-sm btn-outline-success" @click="triggerCsvExport">Export History (CSV)</button>
      </div>

      <div class="table-responsive mb-3">
        <table class="table table-bordered bg-white align-middle">
          <thead class="table-light">
            <tr><th>ID</th><th>Trek</th><th>Location</th><th>Dates</th><th>Status</th><th>Booked On</th><th>Action</th></tr>
          </thead>
          <tbody>
            <tr v-for="b in bookings" :key="b.id">
              <td>{{ b.id }}</td>
              <td>{{ b.trek_name }}</td>
              <td>{{ b.location }}</td>
              <td>{{ b.start_date }} to {{ b.end_date }}</td>
              <td><span class="badge" :class="b.status === 'Booked' ? 'bg-primary' : (b.status === 'Completed' ? 'bg-success' : 'bg-secondary')">{{ b.status }}</span></td>
              <td>{{ b.booking_date?.slice(0, 10) }}</td>
              <td>
                <button v-if="b.status === 'Booked'" class="btn btn-sm btn-outline-danger" @click="cancelBooking(b.id)">Cancel</button>
                <span v-else class="text-muted small">-</span>
              </td>
            </tr>
            <tr v-if="!bookings.length"><td colspan="7" class="text-center text-muted">No trekking history yet.</td></tr>
          </tbody>
        </table>
      </div>

      <div v-if="exportsList.length" class="card">
        <div class="card-header fw-semibold">CSV Exports</div>
        <ul class="list-group list-group-flush">
          <li v-for="ex in exportsList" :key="ex.id" class="list-group-item d-flex justify-content-between align-items-center">
            <span>Export No.{{ ex.id }} : <span class="badge bg-info text-dark">{{ ex.status }}</span></span>
            <button v-if="ex.file_ready" class="btn btn-sm btn-success" @click="downloadCsv(ex.id)">Download CSV</button>
          </li>
        </ul>
      </div>
    </div>

    <!-- PROFILE -->
    <div v-if="tab === 'profile'" class="col-md-6">
      <div class="card">
        <div class="card-body">
          <form @submit.prevent="updateProfile">
            <div class="mb-3">
              <label class="form-label">Name</label>
              <input v-model="profileForm.name" class="form-control" required />
            </div>
            <div class="mb-3">
              <label class="form-label">Phone</label>
              <input v-model="profileForm.phone" class="form-control" />
            </div>
            <div class="mb-3">
              <label class="form-label">Bio</label>
              <textarea v-model="profileForm.bio" class="form-control" rows="2"></textarea>
            </div>
            <div class="mb-3">
              <label class="form-label">New Password (optional)</label>
              <input v-model="profileForm.password" type="password" minlength="6" class="form-control" />
            </div>
            <button class="btn btn-primary">Save Profile</button>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from "vue";
import { apiFetch, getToken } from "/src/api.js";

const props = defineProps({ user: { type: Object, required: true } });
const emit = defineEmits(["profile-updated"]);

const tab = ref("browse");
const treks = ref([]);
const bookings = ref([]);
const exportsList = ref([]);
const cachedHit = ref(false);
const message = ref("");
const error = ref("");
const exportAlert = ref("");

const filters = reactive({ q: "", difficulty: "", location: "", max_duration: "" });
const profileForm = reactive({
  name: props.user.name || "",
  phone: props.user.phone || "",
  bio: props.user.bio || "",
  password: "",
});

const activeBookedTrekIds = computed(() =>
  new Set(bookings.value.filter((b) => b.status === "Booked").map((b) => b.trek_id))
);

async function loadTreks() {
  const params = new URLSearchParams();
  if (filters.q) params.set("q", filters.q);
  if (filters.difficulty) params.set("difficulty", filters.difficulty);
  if (filters.location) params.set("location", filters.location);
  if (filters.max_duration) params.set("max_duration", filters.max_duration);
  const data = await apiFetch(`/api/user/treks?${params.toString()}`);
  treks.value = data.treks;
  cachedHit.value = Boolean(data.cached);
}

async function loadBookings() {
  const data = await apiFetch("/api/user/bookings");
  bookings.value = data.bookings;
}

async function loadExports() {
  const data = await apiFetch("/api/user/exports");
  exportsList.value = data.exports;
}

async function refreshAll() {
  try {
    await Promise.all([loadTreks(), loadBookings(), loadExports()]);
  } catch (err) {
    error.value = err.message;
  }
}

async function bookTrek(trekId) {
  message.value = "";
  error.value = "";
  try {
    await apiFetch(`/api/user/treks/${trekId}/book`, { method: "POST" });
    message.value = "Trek booked successfully!";
    await Promise.all([loadTreks(), loadBookings()]);
  } catch (err) {
    error.value = err.message;
  }
}

async function cancelBooking(bookingId) {
  message.value = "";
  error.value = "";
  try {
    await apiFetch(`/api/user/bookings/${bookingId}/cancel`, { method: "POST" });
    message.value = "Booking cancelled.";
    await Promise.all([loadTreks(), loadBookings()]);
  } catch (err) {
    error.value = err.message;
  }
}

async function updateProfile() {
  message.value = "";
  error.value = "";
  try {
    const data = await apiFetch("/api/auth/profile", {
      method: "PUT",
      body: JSON.stringify(profileForm),
    });
    profileForm.password = "";
    message.value = "Profile updated.";
    emit("profile-updated", data.user);
  } catch (err) {
    error.value = err.message;
  }
}

async function triggerCsvExport() {
  exportAlert.value = "";
  error.value = "";
  try {
    const data = await apiFetch("/api/user/exports/csv", { method: "POST" });
    const jobId = data.job.id;
    exportAlert.value = `Export job #${jobId} started...`;
    await loadExports();

    const poll = setInterval(async () => {
      try {
        await loadExports();
        const job = exportsList.value.find((j) => j.id === jobId);
        if (job && job.status === "Completed") {
          clearInterval(poll);
          exportAlert.value = `CSV Export #${jobId} is complete! Click Download below.`;
        } else if (job && job.status === "Failed") {
          clearInterval(poll);
          error.value = `CSV Export #${jobId} failed: ${job.error_message}`;
        }
      } catch {
        clearInterval(poll);
      }
    }, 1200);
  } catch (err) {
    error.value = err.message;
  }
}

async function downloadCsv(jobId) {
  const res = await fetch(`/api/user/exports/${jobId}/download`, {
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  if (!res.ok) {
    error.value = "Failed to download CSV.";
    return;
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `trekking_history_${jobId}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

onMounted(refreshAll);
</script>
