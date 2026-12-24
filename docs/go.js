// Every orinnco.com link to the ORINNCO app goes through this file.
// If the app ever moves to another server, change APP below (and APP_URL in the app's
// secrets) and every printed QR code, email and Instagram link keeps working.
(function () {
  var APP = "https://orinnco-research.streamlit.app";

  var meta = document.querySelector('meta[name="orn-target"]');
  var target = meta ? meta.getAttribute("content") : "/";
  var params = new URLSearchParams(location.search);

  if (target === "verify") {
    // orinnco.com/verify/?id=ID  ->  certificate check on the Plans page
    var id = (params.get("id") || params.get("verify") || "").trim();
    params.delete("id");
    params.delete("verify");
    target = "/pricing";
    if (id) params.set("verify", id);
    else params.set("tab", "verify");
  }

  var url = new URL(APP + target);
  params.forEach(function (value, key) { url.searchParams.set(key, value); });
  url.hash = location.hash;

  var link = document.getElementById("go");
  if (link) link.href = url.toString();
  location.replace(url.toString());
})();
