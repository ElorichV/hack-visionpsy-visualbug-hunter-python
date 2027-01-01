const headings = {
  default: "Trail essentials",
  checkout: "Review checkout",
  settings: "Store preferences",
  clean: "Clean reference",
};
const requested = new URLSearchParams(location.search).get("state");
const state = Object.hasOwn(headings, requested) ? requested : "default";
document.body.dataset.state = state;
document.getElementById("title").textContent = headings[state];
document.querySelector(`nav a[href="?state=${state}"]`).setAttribute("aria-current", "page");
document.getElementById("primary").addEventListener("click", () => {
  document.getElementById("status").textContent = "Preview action completed.";
});
