const chartData = JSON.parse(document.getElementById("chart-data").textContent);
new Chart(document.getElementById("monthly-chart"), {
  type: "bar",
  data: {
    labels: chartData.labels,
    datasets: [{ label: "Biten kitap", data: chartData.values, backgroundColor: "#047857" }],
  },
  options: {
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
  },
});
