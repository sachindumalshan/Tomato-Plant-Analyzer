// server.js
const path = require('path');
require('dotenv').config({ path: path.join(__dirname, '.env') });

const express = require('express');
const mongoose = require('mongoose');
const cors = require('cors');
const app = express();

// Middleware
app.use(cors());
app.use(express.json());

const db = mongoose.connection;
db.on('error', (err) => console.error('MongoDB connection error:', err));

// Define schemas and models with explicit collection names
// Assuming the time series collections have a time field named 'timestamp'
const heightSchema = new mongoose.Schema({
  plant_id: Number,
  metric: String,
  value: Number,
  baseline: Number,
  growth: Number,
  sample_count: Number,
  is_baseline: Boolean,
  data: String,
  line: String,
  timestamp: Date,
  source: String,
});
const Height = mongoose.model('Height', heightSchema, 'plant_height');

const areaSchema = new mongoose.Schema({
  plant_id: Number,
  metric: String,
  value: Number,
  baseline: Number,
  growth: Number,
  sample_count: Number,
  is_baseline: Boolean,
  data: String,
  line: String,
  timestamp: Date,
  source: String,
});
const Area = mongoose.model('Area', areaSchema, 'plant_area');

const statusSchema = new mongoose.Schema({
  plant_id: Number,
  data: String,
  line: String,
  timestamp: Date,
  source: String,
});
const Status = mongoose.model('Status', statusSchema, 'plant_status');

const soilSchema = new mongoose.Schema({
  plant_id: Number,
  data: String,
  line: String,
  timestamp: Date,
  source: String,
});
const Soil = mongoose.model('Soil', soilSchema, 'plant_soil');

const tempSchema = new mongoose.Schema({
  plant_id: Number,
  data: String,
  line: String,
  timestamp: Date,
  source: String,
});
const Temp = mongoose.model('Temp', tempSchema, 'plant_temp');

const imagesSchema = new mongoose.Schema({
  plant_id: Number,
  height: Number,
  height_base: Number,
  height_growth: Number,
  area: Number,
  area_base: Number,
  area_growth: Number,
  sample_count: Number,
  is_baseline: Boolean,
  data: String,
  filename: String,
  image_data: String,
  timestamp: Date,
  source: String,
});
const Images = mongoose.model('Images', imagesSchema, 'plant_images');

// Define routes
app.get('/api/height', async (req, res) => {
  try {
    const heights = await Height.find().sort({ timestamp: -1 });
    res.json(heights);
  } catch (error) {
    res.status(500).send('Error retrieving height data');
  }
});

app.get('/api/area', async (req, res) => {
  try {
    const areas = await Area.find().sort({ timestamp: -1 });
    res.json(areas);
  } catch (error) {
    res.status(500).send('Error retrieving area data');
  }
});

app.get('/api/status', async (req, res) => {
  try {
    const statuss = await Status.find().sort({ timestamp: -1 });
    res.json(statuss);
  } catch (error) {
    res.status(500).send('Error retrieving area data');
  }
});

app.get('/api/soil', async (req, res) => {
  try {
    const soils = await Soil.find().sort({ timestamp: -1 });
    res.json(soils);
  } catch (error) {
    res.status(500).send('Error retrieving soil data');
  }
});

app.get('/api/temp', async (req, res) => {
  try {
    const temps = await Temp.find().sort({ timestamp: -1 });
    res.json(temps);
  } catch (error) {
    res.status(500).send('Error retrieving temperature data');
  }
});

app.get('/api/images', async (req, res) => {
  try {
    const images = await Images.find().sort({ timestamp: -1 });
    res.json(images);
  } catch (error) {
    res.status(500).send('Error retrieving images');
  }
});

app.get('/api/health', (req, res) => {
  res.json({
    status: db.readyState === 1 ? 'connected' : 'disconnected',
    database: db.name,
    timestamp: new Date().toISOString(),
  });
});

// Start server
const PORT = process.env.PORT || 5000;
const MONGODB_URI =
  process.env.MONGODB_URI || 'mongodb://127.0.0.1:27017/tomato_analyzer';

mongoose
  .connect(MONGODB_URI)
  .then(() => {
    console.log('Connected to MongoDB');
    app.listen(PORT, () => console.log(`Server running on port ${PORT}`));
  })
  .catch((error) => {
    console.error('Failed to connect to MongoDB:', error);
    process.exitCode = 1;
  });
