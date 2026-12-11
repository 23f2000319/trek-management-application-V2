<template>
  <div>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark mb-4">
      <div class="container">
        <span class="navbar-brand fw-bold">TrekMate</span>
        <div v-if="user" class="d-flex align-items-center gap-3 text-white">
          <span class="small">{{ user.name }} <span class="badge bg-info text-dark text-uppercase">{{ user.role }}</span></span>
          <button class="btn btn-sm btn-outline-light" @click="logout">Logout</button>
        </div>
      </div>
    </nav>

    <main class="container pb-5">
      <div v-if="loading" class="text-center py-5 text-muted">Loading...</div>
      <AuthView v-else-if="!user" @authenticated="onAuthenticated" />
      <AdminDashboard v-else-if="user.role === 'admin'" />
      <StaffDashboard v-else-if="user.role === 'staff'" />
      <UserDashboard v-else :user="user" @profile-updated="user = $event" />
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { apiFetch, getToken, setToken } from "/src/api.js";
import AuthView from "/src/components/AuthView.vue";
import AdminDashboard from "/src/components/AdminDashboard.vue";
import StaffDashboard from "/src/components/StaffDashboard.vue";
import UserDashboard from "/src/components/UserDashboard.vue";

const user = ref(null);
const loading = ref(true);

async function loadSession() {
  if (!getToken()) {
    loading.value = false;
    return;
  }
  try {
    const data = await apiFetch("/api/auth/me");
    user.value = data.user;
  } catch {
    setToken("");
    user.value = null;
  } finally {
    loading.value = false;
  }
}

function onAuthenticated(loggedInUser) {
  user.value = loggedInUser;
}

function logout() {
  setToken("");
  user.value = null;
}

onMounted(loadSession);
</script>
