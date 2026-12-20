# Notebooks

Optional exploratory notebooks go here. They are not part of the runtime.

Recommended workflow once real data exists:

1. Export readings from PostgreSQL:
   `SELECT received_at, soil_moisture, temperature, humidity, light_intensity FROM sensor_readings;`
2. Explore evapotranspiration patterns per crop and soil type.
3. Only train a model after collecting enough labelled field data.
4. Compare against the baseline in `backend/app/analytics/predictor.py`.
