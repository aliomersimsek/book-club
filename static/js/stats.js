const chartData = JSON.parse(document.getElementById("chart-data").textContent);
if (document.documentElement.classList.contains("dark")) {
  Chart.defaults.color = "#bfb9b4";
  Chart.defaults.borderColor = "#393431";
}
new Chart(document.getElementById("monthly-chart"), {
  type: "bar",
  data: {
    labels: chartData.labels,
    datasets: [{ label: "Biten kitap", data: chartData.values, backgroundColor: document.documentElement.classList.contains("dark") ? "#34d399" : "#065f46", borderRadius: 6, maxBarThickness: 28 }],
  },
  options: {
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 8, font: { size: 11 } } },
      y: { beginAtZero: true, border: { display: false }, ticks: { precision: 0 } },
    },
  },
});
