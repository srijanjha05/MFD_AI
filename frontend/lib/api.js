import axios from "axios";

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL,
});

export async function login(username, password) {
  const res = await api.post("/auth/login", { username, password });
  return res.data;
}

export async function getSettings(mfdId) {
  const res = await api.get("/settings", { params: { mfd_id: mfdId } });
  return res.data;
}

export async function patchSettings(mfdId, data) {
  const res = await api.patch("/settings", data, { params: { mfd_id: mfdId } });
  return res.data;
}

export async function getAlerts(params = {}) {
  const res = await api.get("/alerts", { params });
  return res.data;
}

export async function approveAlert(alertId) {
  const res = await api.post(`/alerts/${alertId}/approve`);
  return res.data;
}

export async function rejectAlert(alertId) {
  const res = await api.post(`/alerts/${alertId}/reject`);
  return res.data;
}

export async function editAlert(alertId, content) {
  const res = await api.patch(`/alerts/${alertId}`, { content });
  return res.data;
}

export async function getHealthMap(params = {}) {
  const res = await api.get("/mfd-accounts/health-map", { params });
  return res.data;
}

export async function getMfdAccount(accountId) {
  const res = await api.get(`/mfd-accounts/${accountId}`);
  return res.data;
}

export async function complianceCheck(content, vars = {}) {
  const res = await api.post("/ai/compliance-check", { content, vars });
  return res.data;
}

export async function createManualAlert(mfdAccountId, content, channel) {
  const res = await api.post("/alerts/manual", {
    mfd_account_id: mfdAccountId,
    content,
    channel,
  });
  return res.data;
}

export async function getFollowStatus(mfdAccountId) {
  const res = await api.get(`/follow-status/${mfdAccountId}`);
  return res.data;
}

export async function updateFollowStatus(mfdAccountId, platform, isFollowing) {
  const res = await api.patch(`/follow-status/${mfdAccountId}/${platform}`, {
    is_following: isFollowing,
  });
  return res.data;
}

export async function generateSimilarContent(postId) {
  const res = await api.post(`/company-posts/${postId}/generate-similar-content`);
  return res.data;
}

export async function getCompetitors() {
  const res = await api.get("/competitors");
  return res.data;
}

export async function addCompetitor(data) {
  const res = await api.post("/competitors", data);
  return res.data;
}

export async function removeCompetitor(competitorId) {
  const res = await api.delete(`/competitors/${competitorId}`);
  return res.data;
}

export async function getCompetitorDevelopments(competitorId, params = {}) {
  const res = await api.get(`/competitors/${competitorId}/developments`, { params });
  return res.data;
}

export async function addCompetitorDevelopment(competitorId, data) {
  const res = await api.post(`/competitors/${competitorId}/developments`, data);
  return res.data;
}

export async function getAllDevelopments(params = {}) {
  const res = await api.get("/competitors/all-developments", { params });
  return res.data;
}

export async function getLatestDigest() {
  const res = await api.get("/competitors/digest/latest");
  return res.data;
}

export async function getDigestHistory() {
  const res = await api.get("/competitors/digest/history");
  return res.data;
}

export async function runJob(jobName) {
  const res = await api.post(`/jobs/run/${jobName}`);
  return res.data;
}

export async function getLatestPlatformDigest(rmId) {
  const res = await api.get("/digest/platform/latest", { params: { rm_id: rmId } });
  return res.data;
}

export async function generatePlatformDigest(rmId) {
  const res = await api.post("/digest/platform/generate", null, { params: { rm_id: rmId } });
  return res.data;
}

export async function getPlatformDigestHistory(rmId, limit = 4) {
  const res = await api.get("/digest/platform/history", { params: { rm_id: rmId, limit } });
  return res.data;
}

export async function getResponsivenessStats() {
  const res = await api.get("/analytics/responsiveness");
  return res.data;
}

export async function getRMResponsiveness(rmId) {
  const res = await api.get(`/analytics/responsiveness/${rmId}`);
  return res.data;
}

export async function getOutcomeStats() {
  const res = await api.get("/analytics/outcomes");
  return res.data;
}

export async function markOutcome(alertId, data) {
  const res = await api.post(`/analytics/outcomes/${alertId}/mark`, data);
  return res.data;
}

export async function checkOutcomes() {
  const res = await api.post("/analytics/outcomes/check");
  return res.data;
}

export async function getConversionStats() {
  const res = await api.get("/analytics/conversions");
  return res.data;
}

export async function getRecentConversions() {
  const res = await api.get("/analytics/conversions/recent");
  return res.data;
}
