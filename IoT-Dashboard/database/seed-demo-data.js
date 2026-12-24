const database = db.getSiblingDB('tomato_analyzer');
const collectionNames = [
  'plant_height',
  'plant_area',
  'plant_status',
  'plant_soil',
  'plant_temp',
];

const existingCollections = collectionNames.filter(
  (name) => database.getCollection(name).countDocuments() > 0
);

if (existingCollections.length > 0) {
  print(
    `Demo seed cancelled; collections already contain data: ${existingCollections.join(', ')}`
  );
  quit(1);
}

const healthByPlant = [
  ['Healthy', 96],
  ['Healthy', 92],
  ['Early Blight', 71],
  ['Healthy', 94],
  ['Yellow Leaf Curl Virus', 68],
  ['Healthy', 89],
  ['Healthy', 97],
  ['Powdery Mildew', 74],
  ['Healthy', 91],
];
const heights = [];
const areas = [];
const statuses = [];
const soils = [];
const temperatures = [];

for (let plant = 1; plant <= 9; plant += 1) {
  const [health, confidence] = healthByPlant[plant - 1];
  for (let day = 5; day >= 0; day -= 1) {
    const timestamp = new Date(Date.now() - day * 24 * 60 * 60 * 1000);
    const height = 5.2 + plant * 0.18 + (5 - day) * 0.52;
    const area = 8.4 + plant * 0.36 + (5 - day) * 1.15;
    const soil = 48 + ((plant * 7 + day * 5) % 35);

    heights.push({
      data: `P${plant}|Height: ${height.toFixed(1)}`,
      timestamp,
      source: 'demo',
    });
    areas.push({
      data: `P${plant}|Area: ${area.toFixed(1)}`,
      timestamp,
      source: 'demo',
    });
    soils.push({
      data: `P${plant}|Soil: ${soil.toFixed(1)}`,
      timestamp,
      source: 'demo',
    });
    statuses.push({
      data: `P${plant}|Status: ${health}|${confidence}%`,
      timestamp,
      source: 'demo',
    });
  }
}

for (let reading = 11; reading >= 0; reading -= 1) {
  const timestamp = new Date(Date.now() - reading * 60 * 60 * 1000);
  const temperature = 23.4 + Math.sin(reading / 2) * 2.2;
  const humidity = 64 + Math.cos(reading / 3) * 8;
  temperatures.push({
    data: `T-${temperature.toFixed(1)}|H-${humidity.toFixed(1)}`,
    timestamp,
    source: 'demo',
  });
}

database.plant_height.insertMany(heights);
database.plant_area.insertMany(areas);
database.plant_status.insertMany(statuses);
database.plant_soil.insertMany(soils);
database.plant_temp.insertMany(temperatures);

print('Inserted synthetic demo sensor readings for all 9 plants.');
print('Every demo document is tagged with source: "demo".');
