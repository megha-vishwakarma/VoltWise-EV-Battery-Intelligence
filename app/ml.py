import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

class BatteryIntelligence:
    """
    Demonstration SOH estimator. The model is trained on synthetic examples so
    the app runs without a proprietary battery dataset. Replace this training
    data with validated, chemistry-specific fleet/bench data before deployment.
    """
    def __init__(self):
        rng = np.random.default_rng(42)
        n = 2500
        cycles = rng.integers(0, 2500, n)
        temp = rng.normal(28, 12, n).clip(-5, 65)
        voltage = rng.normal(360, 35, n).clip(250, 500)
        capacity_ratio = rng.uniform(.55, 1.02, n)
        # Synthetic degradation relationship, with modest noise.
        soh = (100 * capacity_ratio - cycles * .004
               - np.maximum(temp - 35, 0) * .12
               - np.maximum(15 - temp, 0) * .035
               + rng.normal(0, 1.5, n)).clip(45, 102)
        x = pd.DataFrame({"temperature_c": temp, "voltage_v": voltage,
                          "cycle_count": cycles, "capacity_ratio": capacity_ratio})
        self.model = Pipeline([
            ("scale", StandardScaler()),
            ("rf", RandomForestRegressor(n_estimators=160, max_depth=12,
                                         min_samples_leaf=3, random_state=42, n_jobs=-1))
        ])
        self.model.fit(x, soh)

    def analyze(self, values):
        ratio = values["current_capacity_kwh"] / values["original_capacity_kwh"]
        frame = pd.DataFrame([{
            "temperature_c": values["temperature_c"],
            "voltage_v": values["voltage_v"],
            "cycle_count": values["cycle_count"],
            "capacity_ratio": ratio
        }])
        soh = float(np.clip(self.model.predict(frame)[0], 0, 100))
        soc = values["state_of_charge_pct"]
        usable = values["current_capacity_kwh"] * soc / 100
        # Conservative illustrative efficiency assumption; user can calibrate it.
        estimated_range = values["current_capacity_kwh"] * (soc / 100) * 5.5
        daily_need = values["daily_distance_km"] / 5.5
        charge_needed = max(0, daily_need - usable)
        alerts = []
        if values["temperature_c"] > 45:
            alerts.append("Battery temperature is elevated. Reduce load and follow the vehicle maker's cooling guidance.")
        elif values["temperature_c"] < 0:
            alerts.append("Low battery temperature may reduce charging and driving performance.")
        if values["voltage_v"] < 300:
            alerts.append("Voltage is unusually low for the example model. Check vehicle-specific limits and telemetry.")
        if soh < 75:
            alerts.append("Estimated SOH is low. Arrange a qualified battery diagnostic.")
        if not alerts:
            alerts.append("No threshold-based warning detected in the supplied readings.")
        return {
            "estimated_soh_pct": round(soh, 1),
            "soh_band": "Good" if soh >= 85 else ("Monitor" if soh >= 75 else "Service check"),
            "estimated_range_km": round(estimated_range, 1),
            "usable_energy_kwh": round(usable, 2),
            "estimated_energy_needed_kwh": round(charge_needed, 2),
            "recommended_charge": charge_needed > 0,
            "alerts": alerts,
            "model_note": "Prototype estimate trained on synthetic data; not a certified battery diagnosis."
        }
