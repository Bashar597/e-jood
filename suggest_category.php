<?php
// Sends the donor's photo to the item classifier (ml/src/api.py) and returns the
// matching option of the donate form as JSON, for example {"category": "clothes"}.

session_start();
header('Content-Type: application/json');

function fail($status, $message) {
  http_response_code($status);
  echo json_encode(['error' => $message]);
  exit;
}

if (!isset($_SESSION['UserFullName'])) {
  fail(401, 'Please log in first.');
}
session_write_close(); // do not block the donor's other pages while the model works

$photo = $_FILES['photo'] ?? null;
if (!$photo || $photo['error'] !== UPLOAD_ERR_OK) {
  fail(400, 'No photo received.');
}

$classifier = getenv('EJOOD_CLASSIFIER_URL') ?: 'http://127.0.0.1:8000/predict';
$ch = curl_init($classifier);
curl_setopt_array($ch, [
  CURLOPT_RETURNTRANSFER => true,
  CURLOPT_POSTFIELDS => ['photo' => new CURLFile($photo['tmp_name'], 'application/octet-stream', 'photo')],
  CURLOPT_CONNECTTIMEOUT => 2,
  CURLOPT_TIMEOUT => 15,
]);
$reply = curl_exec($ch);
$status = curl_getinfo($ch, CURLINFO_HTTP_CODE);
curl_close($ch);

if ($status !== 200) {
  fail(502, 'The classifier could not read this photo.');
}

// The model's class names and the values used by the form in add_item.php
$options = [
  'book' => 'Books',
  'bottle' => 'water Bottle',
  'clothing' => 'clothes',
  'electronics' => 'Electronics',
  'food' => 'Food',
  'footwear' => 'Footwear',
  'furniture' => 'Furniture',
  'toy' => 'Toys',
];
$best = json_decode($reply, true)['predictions'][0] ?? null;
if (!$best || !isset($options[$best['category']]) || $best['probability'] < 0.5) {
  fail(422, 'The classifier is not sure about this photo.');
}
echo json_encode(['category' => $options[$best['category']]]);
