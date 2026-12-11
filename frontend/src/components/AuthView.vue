<template>
  <div class="row justify-content-center mt-4">
    <div class="col-md-6 col-lg-5">
      <div class="card shadow-sm">
        <div class="card-header bg-white">
          <ul class="nav nav-tabs card-header-tabs">
            <li class="nav-item">
              <button class="nav-link" :class="{ active: mode === 'login' }" @click="mode = 'login'; error = ''">
                Login
              </button>
            </li>
            <li class="nav-item">
              <button class="nav-link" :class="{ active: mode === 'register' }" @click="mode = 'register'; error = ''">
                Trekker Register
              </button>
            </li>
          </ul>
        </div>
        <div class="card-body p-4">
          <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>

          <form v-if="mode === 'login'" @submit.prevent="handleLogin">
            <h5 class="mb-3">Sign In</h5>
            <div class="mb-3">
              <label class="form-label">Email</label>
              <input v-model="loginForm.email" type="email" class="form-control" required />
            </div>
            <div class="mb-3">
              <label class="form-label">Password</label>
              <input v-model="loginForm.password" type="password" class="form-control" required />
            </div>
            <button class="btn btn-primary w-100" :disabled="loading">
              {{ loading ? "Signing in..." : "Login" }}
            </button>
            <div class="form-text mt-3">
              Admin and Trek Staff log in here. Only Trekkers self-register.
            </div>
          </form>

          <form v-else @submit.prevent="handleRegister">
            <h5 class="mb-3">Trekker Registration</h5>
            <div class="mb-3">
              <label class="form-label">Full Name</label>
              <input v-model="regForm.name" type="text" class="form-control" required />
            </div>
            <div class="mb-3">
              <label class="form-label">Email</label>
              <input v-model="regForm.email" type="email" class="form-control" required />
            </div>
            <div class="mb-3">
              <label class="form-label">Phone</label>
              <input v-model="regForm.phone" type="text" class="form-control" />
            </div>
            <div class="mb-3">
              <label class="form-label">Password (min 6 chars)</label>
              <input v-model="regForm.password" type="password" minlength="6" class="form-control" required />
            </div>
            <button class="btn btn-success w-100" :disabled="loading">
              {{ loading ? "Creating account..." : "Register" }}
            </button>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from "vue";
import { apiFetch, setToken } from "/src/api.js";

const emit = defineEmits(["authenticated"]);

const mode = ref("login");
const loading = ref(false);
const error = ref("");

const loginForm = reactive({ email: "", password: "" });
const regForm = reactive({ name: "", email: "", phone: "", password: "" });

async function handleLogin() {
  error.value = "";
  loading.value = true;
  try {
    const data = await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(loginForm),
    });
    setToken(data.access_token);
    emit("authenticated", data.user);
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}

async function handleRegister() {
  error.value = "";
  loading.value = true;
  try {
    const data = await apiFetch("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(regForm),
    });
    setToken(data.access_token);
    emit("authenticated", data.user);
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}
</script>
