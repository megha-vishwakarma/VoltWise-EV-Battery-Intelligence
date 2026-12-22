const $ = id => document.getElementById(id);
const map = L.map('map').setView([18.56,73.83], 11);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© OpenStreetMap'}).addTo(map);
let stationLayer = L.layerGroup().addTo(map), routeLayer = null;
function showStations(data){
  stationLayer.clearLayers();
  const stations = data.stations || [];
  stations.forEach(s=>{
    if(s.lat == null || s.lon == null) return;
    L.circleMarker([s.lat,s.lon],{radius:7,color:'#0b1711',weight:2,fillColor:'#b8f36a',fillOpacity:1})
      .bindPopup(`<b>${escapeHtml(s.name)}</b><br>${escapeHtml(s.status)}<br>${s.distance_km} km away`).addTo(stationLayer);
  });
  $('stationSource').textContent = (data.source || 'RESULTS').toUpperCase();
  $('stationList').innerHTML = stations.length ? stations.map(s=>`
    <article class="station-card"><h3>${escapeHtml(s.name)}</h3>
    <p>${escapeHtml(s.address || 'Address not supplied')}</p><p>${escapeHtml(s.status || 'Status unavailable')}</p>
    <p>Connector: ${escapeHtml((s.connectors||[]).join(', ') || 'Not listed')}</p>
    <div class="distance">${s.distance_km ?? '—'} KM FROM START</div></article>`).join('') :
    '<div class="empty-stations">No matching stations returned. Try a wider search radius or another connector.</div>';
  if(stations.length){const pts=stations.filter(s=>s.lat!=null&&s.lon!=null).map(s=>[s.lat,s.lon]);if(pts.length)map.fitBounds(pts,{padding:[25,25],maxZoom:13});}
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
$('batteryForm').addEventListener('submit',async e=>{
  e.preventDefault();const button=e.submitter;button.disabled=true;button.textContent='Analysing…';
  try{
    const payload=Object.fromEntries(new FormData(e.target).entries());
    Object.keys(payload).forEach(k=>payload[k]=Number(payload[k]));
    const r=await fetch('/api/battery/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    const d=await r.json();if(!r.ok)throw new Error(d.detail||'Analysis failed');
    $('metricSoh').innerHTML=`${d.estimated_soh_pct}<small>%</small>`;
    $('metricRange').innerHTML=`${d.estimated_range_km}<small> km</small>`;
    $('metricEnergy').innerHTML=`${d.estimated_energy_needed_kwh}<small> kWh</small>`;
    $('analysisResult').classList.remove('empty');
    $('analysisResult').innerHTML=`<div class="eyebrow">MODEL ESTIMATE / ${escapeHtml(d.soh_band.toUpperCase())}</div><div class="soh">${d.estimated_soh_pct}<small>% SOH</small></div><p>Estimated range: <b>${d.estimated_range_km} km</b> · Usable energy: <b>${d.usable_energy_kwh} kWh</b></p><h3>Battery observations</h3><ul>${d.alerts.map(a=>`<li>${escapeHtml(a)}</li>`).join('')}</ul><p class="model-note">${escapeHtml(d.model_note)}</p>`;
  }catch(err){alert(err.message)}finally{button.disabled=false;button.innerHTML='Analyse battery <b>→</b>'}
});
$('nearbyBtn').addEventListener('click',async()=>{
  const lat=Number($('startLat').value),lon=Number($('startLon').value);
  try{const r=await fetch(`/api/stations/nearby?lat=${lat}&lon=${lon}&radius_km=25&connector=${encodeURIComponent($('connector').value)}`);const d=await r.json();if(!r.ok)throw new Error(d.detail);showStations(d);map.setView([lat,lon],12);L.marker([lat,lon]).addTo(map).bindPopup('Search starting point').openPopup();}
  catch(e){alert(e.message||'Station search failed')}
});
$('routeBtn').addEventListener('click',async()=>{
  const btn=$('routeBtn');btn.disabled=true;btn.textContent='Planning route…';
  const payload={start_lat:Number($('startLat').value),start_lon:Number($('startLon').value),end_lat:Number($('endLat').value),end_lon:Number($('endLon').value),range_km:Number($('rangeKm').value),connector:$('connector').value};
  try{
    const r=await fetch('/api/route/recommend',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    const d=await r.json();if(!r.ok)throw new Error(d.detail||'Route failed');
    if(routeLayer)map.removeLayer(routeLayer);
    routeLayer=L.polyline(d.route.coordinates,{color:'#b8f36a',weight:5,opacity:.9}).addTo(map);
    L.marker([payload.start_lat,payload.start_lon]).addTo(map).bindPopup('Start');
    L.marker([payload.end_lat,payload.end_lon]).addTo(map).bindPopup('Destination');
    map.fitBounds(routeLayer.getBounds(),{padding:[30,30]});
    showStations({stations:d.recommendations.suggested_stations,source:'Route candidates'});
    const note=document.createElement('div');note.className='empty-stations';note.textContent=`Route: ${d.route.distance_km} km · Approx. ${d.route.duration_min} min. ${d.recommendations.range_check} ${d.message}`;
    $('stationList').prepend(note);
  }catch(e){alert(e.message||'Could not plan route')}finally{btn.disabled=false;btn.innerHTML='Plan charging route <b>→</b>'}
});
