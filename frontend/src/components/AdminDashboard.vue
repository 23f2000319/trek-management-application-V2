<template>
  <div>
    <h4 class="mb-3">Admin Dashboard</h4>

    <div class="row g-3 mb-4">
      <div class="col-6 col-md-3">
        <div class="card text-bg-primary"><div class="card-body py-2">
          <div class="small">Total Treks</div><div class="fs-4 fw-bold">{{ stats.total_treks ?? 0 }}</div>
        </div></div>
      </div>
      <div class="col-6 col-md-3">
        <div class="card text-bg-success"><div class="card-body py-2">
          <div class="small">Open Treks</div><div class="fs-4 fw-bold">{{ stats.open_treks ?? 0 }}</div>
        </div></div>
      </div>
      <div class="col-6 col-md-3">
        <div class="card text-bg-info"><div class="card-body py-2">
          <div class="small">Users | Staff</div>
          <div class="fs-4 fw-bold">{{ stats.total_users ?? 0 }} | {{ stats.total_staff ?? 0 }}</div>
        </div></div>
      </div>
      <div class="col-6 col-md-3">
        <div class="card text-bg-dark"><div class="card-body py-2">
          <div class="small">Total Bookings</div><div class="fs-4 fw-bold">{{ stats.total_bookings ?? 0 }}</div>
        </div></div>
      </div>
    </div>

    <div v-if="message" class="alert alert-success py-2">{{ message }}</div>
    <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>

    <ul class="nav nav-tabs mb-3">
      <li class="nav-item">
        <button class="nav-link" :class="{ active: tab === 'treks' }" @click="tab = 'treks'">Treks and Staff Assignment</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{ active: tab === 'users' }" @click="tab = 'users'">Users and Staff</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{ active: tab === 'reports' }" @click="tab = 'reports'">Bookings and Reports</button>
      </li>
    </ul>

    <!-- TREKS TAB -->
    <div v-if="tab === 'treks'">
      <div class="card mb-3">
        <div class="card-header fw-semibold">{{ editingTrekId ? 'Edit Trek #' + editingTrekId : 'Create New Trek' }}</div>
        <div class="card-body">
          <form @submit.prevent="saveTrek" class="row g-2">
            <div class="col-md-4"><input v-model="trekForm.name" class="form-control" placeholder="Trek Name" required /></div>
            <div class="col-md-4"><input v-model="trekForm.location" class="form-control" placeholder="Location" required /></div>
            <div class="col-md-2">
              <select v-model="trekForm.difficulty" class="form-select">
                <option>Easy</option><option>Moderate</option><option>Hard</option>
              </select>
            </div>
            <div class="col-md-2">
              <select v-model="trekForm.status" class="form-select">
                <option>Pending</option><option>Approved</option><option>Open</option><option>Started</option><option>Closed</option><option>Completed</option>
              </select>
            </div>
            <div class="col-md-2"><input v-model.number="trekForm.duration_days" type="number" min="1" class="form-control" placeholder="Days" required /></div>
            <div class="col-md-2"><input v-model.number="trekForm.total_slots" type="number" min="1" class="form-control" placeholder="Slots" required /></div>
            <div class="col-md-3"><input v-model="trekForm.start_date" type="date" class="form-control" required /></div>
            <div class="col-md-3"><input v-model="trekForm.end_date" type="date" class="form-control" required /></div>
            <div class="col-md-2">
              <select v-model="trekForm.assigned_staff_id" class="form-select">
                <option value="">Unassigned</option>
                <option v-for="s in staffList" :key="s.id" :value="s.id">{{ s.name }}</option>
              </select>
            </div>
            <div class="col-md-9"><input v-model="trekForm.instructions" class="form-control" placeholder="Trek Instructions" /></div>
            <div class="col-md-3 d-flex gap-2">
              <button class="btn btn-primary flex-grow-1">{{ editingTrekId ? 'Update' : 'Create Trek' }}</button>
              <button v-if="editingTrekId" type="button" class="btn btn-secondary" @click="resetTrekForm">Cancel</button>
            </div>
          </form>
        </div>
      </div>

      <div class="row g-2 mb-2">
        <div class="col-md-4"><input v-model="trekSearch.q" @input="loadTreks" class="form-control" placeholder="Search treks by name or location..." /></div>
        <div class="col-md-3">
          <select v-model="trekSearch.status" @change="loadTreks" class="form-select">
            <option value="">All Statuses</option>
            <option>Pending</option><option>Approved</option><option>Open</option><option>Started</option><option>Closed</option><option>Completed</option>
          </select>
        </div>
        <div class="col-md-3">
          <select v-model="trekSearch.difficulty" @change="loadTreks" class="form-select">
            <option value="">All Difficulties</option>
            <option>Easy</option><option>Moderate</option><option>Hard</option>
          </select>
        </div>
      </div>

      <div class="table-responsive">
        <table class="table table-sm table-bordered bg-white align-middle">
          <thead class="table-light">
            <tr>
              <th>ID</th><th>Name</th><th>Location</th><th>Difficulty</th><th>Dates</th><th>Slots</th><th>Status</th><th>Assigned Staff</th><th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="t in treks" :key="t.id">
              <td>{{ t.id }}</td>
              <td>{{ t.name }}</td>
              <td>{{ t.location }}</td>
              <td>{{ t.difficulty }} ({{ t.duration_days }}d)</td>
              <td>{{ t.start_date }} to {{ t.end_date }}</td>
              <td>{{ t.available_slots }} / {{ t.total_slots }}</td>
              <td><span class="badge bg-secondary">{{ t.status }}</span></td>
              <td>
                <select class="form-select form-select-sm" :value="t.assigned_staff_id || ''" @change="assignStaff(t.id, $event.target.value)">
                  <option value="">Unassigned</option>
                  <option v-for="s in staffList" :key="s.id" :value="s.id">{{ s.name }}</option>
                </select>
              </td>
              <td class="text-nowrap">
                <button class="btn btn-sm btn-outline-primary me-1" @click="editTrek(t)">Edit</button>
                <button class="btn btn-sm btn-outline-danger" @click="deleteTrek(t.id)">Delete</button>
              </td>
            </tr>
            <tr v-if="!treks.length"><td colspan="9" class="text-center text-muted">No treks found.</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- USERS & STAFF TAB -->
    <div v-if="tab === 'users'">
      <div class="card mb-3">
        <div class="card-header fw-semibold">Add Trek Staff Account</div>
        <div class="card-body">
          <form @submit.prevent="createStaff" class="row g-2">
            <div class="col-md-3"><input v-model="staffForm.name" class="form-control" placeholder="Staff Name" required /></div>
            <div class="col-md-3"><input v-model="staffForm.email" type="email" class="form-control" placeholder="Staff Email" required /></div>
            <div class="col-md-2"><input v-model="staffForm.phone" class="form-control" placeholder="Phone" /></div>
            <div class="col-md-2"><input v-model="staffForm.password" type="password" minlength="6" class="form-control" placeholder="Password" required /></div>
            <div class="col-md-2"><button class="btn btn-success w-100">Add Staff</button></div>
          </form>
        </div>
      </div>

      <div class="row g-2 mb-2">
        <div class="col-md-5"><input v-model="userSearch.q" @input="loadUsers" class="form-control" placeholder="Search users or staff by name/email..." /></div>
        <div class="col-md-3">
          <select v-model="userSearch.role" @change="loadUsers" class="form-select">
            <option value="">All Roles</option>
            <option value="staff">Staff</option>
            <option value="user">Trekkers</option>
          </select>
        </div>
      </div>

      <div class="table-responsive">
        <table class="table table-sm table-bordered bg-white align-middle">
          <thead class="table-light">
            <tr><th>ID</th><th>Name</th><th>Email</th><th>Role</th><th>Active</th><th>Blacklisted</th><th>Actions</th></tr>
          </thead>
          <tbody>
            <tr v-for="u in users" :key="u.id">
              <td>{{ u.id }}</td>
              <td>{{ u.name }}</td>
              <td>{{ u.email }}</td>
              <td><span class="badge bg-info text-dark">{{ u.role }}</span></td>
              <td><span class="badge" :class="u.is_active ? 'bg-success' : 'bg-warning text-dark'">{{ u.is_active ? 'Active' : 'Inactive' }}</span></td>
              <td><span class="badge" :class="u.is_blacklisted ? 'bg-danger' : 'bg-light text-dark'">{{ u.is_blacklisted ? 'Blacklisted' : 'No' }}</span></td>
              <td class="text-nowrap">
                <button class="btn btn-sm btn-outline-warning me-1" @click="toggleUserStatus(u, 'is_active')">
                  {{ u.is_active ? 'Deactivate' : 'Activate' }}
                </button>
                <button class="btn btn-sm btn-outline-danger" @click="toggleUserStatus(u, 'is_blacklisted')">
                  {{ u.is_blacklisted ? 'Unblacklist' : 'Blacklist' }}
                </button>
              </td>
            </tr>
            <tr v-if="!users.length"><td colspan="7" class="text-center text-muted">No users found.</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- REPORTS & BOOKINGS TAB -->
    <div v-if="tab === 'reports'">
      <div class="card mb-3">
        <div class="card-header fw-semibold d-flex justify-content-between align-items-center">
          <span>Scheduled Jobs</span>
          <div class="d-flex gap-2">
            <button class="btn btn-sm btn-outline-primary" @click="triggerDemoJob('reminders')">Run Daily Reminders Now</button>
            <button class="btn btn-sm btn-outline-success" @click="triggerDemoJob('monthly')">Generate Monthly Report Now</button>
          </div>
        </div>
      </div>

      <div class="row g-3">
        <div class="col-md-5">
          <h6>Popular Treks</h6>
          <table class="table table-sm table-bordered bg-white">
            <thead class="table-light"><tr><th>Trek</th><th>Status</th><th>Bookings</th></tr></thead>
            <tbody>
              <tr v-for="p in popularTreks" :key="p.id">
                <td>{{ p.name }} ({{ p.location }})</td>
                <td>{{ p.status }}</td>
                <td>{{ p.booking_count }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="col-md-7">
          <h6>All Historical Bookings</h6>
          <table class="table table-sm table-bordered bg-white">
            <thead class="table-light"><tr><th>ID</th><th>User</th><th>Trek</th><th>Status</th><th>Date</th></tr></thead>
            <tbody>
              <tr v-for="b in bookings" :key="b.id">
                <td>{{ b.id }}</td>
                <td>{{ b.user_name }}</td>
                <td>{{ b.trek_name }}</td>
                <td><span class="badge bg-secondary">{{ b.status }}</span></td>
                <td>{{ b.booking_date?.slice(0, 10) }}</td>
              </tr>
              <tr v-if="!bookings.length"><td colspan="5" class="text-center text-muted">No bookings yet.</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from "vue";
import { apiFetch } from "/src/api.js";

const tab = ref("treks");
const stats = ref({});
const treks = ref([]);
const users = ref([]);
const staffList = ref([]);
const bookings = ref([]);
const popularTreks = ref([]);
const message = ref("");
const error = ref("");

const trekSearch = reactive({ q: "", status: "", difficulty: "" });
const userSearch = reactive({ q: "", role: "" });

const editingTrekId = ref(null);
const trekForm = reactive({
  name: "",
  location: "",
  difficulty: "Moderate",
  duration_days: 3,
  total_slots: 15,
  status: "Open",
  start_date: "",
  end_date: "",
  assigned_staff_id: "",
  instructions: "Carry water, valid ID, and trekking shoes.",
});

const staffForm = reactive({ name: "", email: "", phone: "", password: "" });

function clearAlerts() {
  message.value = "";
  error.value = "";
}

async function loadDashboard() {
  const data = await apiFetch("/api/admin/dashboard");
  stats.value = data.stats;
}

async function loadTreks() {
  const params = new URLSearchParams();
  if (trekSearch.q) params.set("q", trekSearch.q);
  if (trekSearch.status) params.set("status", trekSearch.status);
  if (trekSearch.difficulty) params.set("difficulty", trekSearch.difficulty);
  const data = await apiFetch(`/api/admin/treks?${params.toString()}`);
  treks.value = data.treks;
}

async function loadUsers() {
  const params = new URLSearchParams();
  if (userSearch.q) params.set("q", userSearch.q);
  if (userSearch.role) params.set("role", userSearch.role);
  const data = await apiFetch(`/api/admin/users?${params.toString()}`);
  users.value = data.users;
}

async function loadStaffList() {
  const data = await apiFetch("/api/admin/users?role=staff");
  staffList.value = data.users.filter((u) => u.is_active && !u.is_blacklisted);
}

async function loadBookingsAndReports() {
  const [bData, rData] = await Promise.all([
    apiFetch("/api/admin/bookings"),
    apiFetch("/api/admin/reports/summary"),
  ]);
  bookings.value = bData.bookings;
  popularTreks.value = rData.popular_treks;
}

async function refreshAll() {
  try {
    await Promise.all([
      loadDashboard(),
      loadTreks(),
      loadUsers(),
      loadStaffList(),
      loadBookingsAndReports(),
    ]);
  } catch (err) {
    error.value = err.message;
  }
}

function resetTrekForm() {
  editingTrekId.value = null;
  Object.assign(trekForm, {
    name: "",
    location: "",
    difficulty: "Moderate",
    duration_days: 3,
    total_slots: 15,
    status: "Open",
    start_date: "",
    end_date: "",
    assigned_staff_id: "",
    instructions: "Carry water, valid ID, and trekking shoes.",
  });
}

function editTrek(t) {
  editingTrekId.value = t.id;
  Object.assign(trekForm, {
    name: t.name,
    location: t.location,
    difficulty: t.difficulty,
    duration_days: t.duration_days,
    total_slots: t.total_slots,
    status: t.status,
    start_date: t.start_date,
    end_date: t.end_date,
    assigned_staff_id: t.assigned_staff_id || "",
    instructions: t.instructions || "",
  });
}

async function saveTrek() {
  clearAlerts();
  try {
    const payload = {
      ...trekForm,
      assigned_staff_id: trekForm.assigned_staff_id ? Number(trekForm.assigned_staff_id) : null,
    };
    if (editingTrekId.value) {
      await apiFetch(`/api/admin/treks/${editingTrekId.value}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      message.value = "Trek updated.";
    } else {
      await apiFetch("/api/admin/treks", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      message.value = "Trek created.";
    }
    resetTrekForm();
    await refreshAll();
  } catch (err) {
    error.value = err.message;
  }
}

async function deleteTrek(id) {
  clearAlerts();
  try {
    await apiFetch(`/api/admin/treks/${id}`, { method: "DELETE" });
    message.value = "Trek removed.";
    await refreshAll();
  } catch (err) {
    error.value = err.message;
  }
}

async function assignStaff(trekId, staffId) {
  clearAlerts();
  try {
    await apiFetch(`/api/admin/treks/${trekId}/assign`, {
      method: "POST",
      body: JSON.stringify({ staff_id: staffId ? Number(staffId) : null }),
    });
    message.value = "Staff assigned.";
    await loadTreks();
  } catch (err) {
    error.value = err.message;
  }
}

async function createStaff() {
  clearAlerts();
  try {
    await apiFetch("/api/admin/staff", {
      method: "POST",
      body: JSON.stringify(staffForm),
    });
    message.value = "Trek Staff created.";
    Object.assign(staffForm, { name: "", email: "", phone: "", password: "" });
    await refreshAll();
  } catch (err) {
    error.value = err.message;
  }
}

async function toggleUserStatus(u, field) {
  clearAlerts();
  try {
    await apiFetch(`/api/admin/users/${u.id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ [field]: !u[field] }),
    });
    message.value = `Updated status for ${u.name}.`;
    await refreshAll();
  } catch (err) {
    error.value = err.message;
  }
}

async function triggerDemoJob(type) {
  clearAlerts();

  try {
    const endpoint =
      type === "reminders"
        ? "/api/admin/jobs/daily-reminders"
        : "/api/admin/jobs/monthly-report";

    await apiFetch(endpoint, { method: "POST" });
  } catch (err) {
    error.value = err.message;
  }
}

onMounted(refreshAll);
</script>
