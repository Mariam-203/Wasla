const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

export async function getRecommendations() {
  const today = new Date();
  const localDate = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0"),
  ].join("-");

  const payload = {
    crop: "Tomato",
    quantity_kg: 1500,
    grade: "A",
    origin: "Beheira",
    destination: "El Obour Market",
    harvest_date: localDate,
    delivery_deadline_hours: 8,
  };

  const response = await fetch(`${API_BASE_URL}/recommendations`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`API Error: ${response.status}`);
  }

  return await response.json();
}

export async function getForecast() {
  const response = await fetch(`${API_BASE_URL}/forecast?horizon=3`);

  if (!response.ok) {
    throw new Error(`Forecast API Error: ${response.status}`);
  }

  return await response.json();
}

export async function getLots() {
  const response = await fetch(`${API_BASE_URL}/lots`);

  if (!response.ok) {
    throw new Error(`Lots API Error: ${response.status}`);
  }

  return await response.json();
}