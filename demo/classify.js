// Runs the classifier in the browser. The steps match ml/src/preprocess.py,
// because a different resize would give the model different input than it was tested on.
const MEAN = [0.485, 0.456, 0.406];
const STD = [0.229, 0.224, 0.225];
const RESIZE = 256;
const SIZE = 224;

// Weights that turn `from` pixels into `to` pixels, as in Pillow's bilinear resize.
function resizeWeights(from, to) {
  const scale = from / to;
  const support = Math.max(scale, 1);
  return Array.from({ length: to }, (_, i) => {
    const center = (i + 0.5) * scale;
    const start = Math.max(0, Math.trunc(center - support + 0.5));
    const end = Math.min(from, Math.trunc(center + support + 0.5));
    const weights = [];
    for (let x = start; x < end; x++) weights.push(Math.max(0, 1 - Math.abs((x + 0.5 - center) / support)));
    const sum = weights.reduce((a, b) => a + b, 0);
    return { start, weights: weights.map((w) => w / sum) };
  });
}

function resize(rgba, width, height, newWidth, newHeight) {
  const rows = new Uint8ClampedArray(newWidth * height * 3);
  resizeWeights(width, newWidth).forEach(({ start, weights }, x) => {
    for (let y = 0; y < height; y++)
      for (let c = 0; c < 3; c++) {
        let sum = 0;
        for (let k = 0; k < weights.length; k++) sum += weights[k] * rgba[(y * width + start + k) * 4 + c];
        rows[(y * newWidth + x) * 3 + c] = Math.floor(sum + 0.5);
      }
  });
  const out = new Uint8ClampedArray(newWidth * newHeight * 3);
  resizeWeights(height, newHeight).forEach(({ start, weights }, y) => {
    for (let x = 0; x < newWidth * 3; x++) {
      let sum = 0;
      for (let k = 0; k < weights.length; k++) sum += weights[k] * rows[(start + k) * newWidth * 3 + x];
      out[y * newWidth * 3 + x] = Math.floor(sum + 0.5);
    }
  });
  return out;
}

// Python's round() sends halves to the even number.
const roundHalfEven = (x) => (x % 1 === 0.5 ? 2 * Math.round(x / 2) : Math.round(x));

export function preprocess({ data, width, height }) {
  const short = Math.min(width, height);
  const newWidth = Math.trunc((RESIZE * width) / short);
  const newHeight = Math.trunc((RESIZE * height) / short);
  const pixels = resize(data, width, height, newWidth, newHeight);
  const left = roundHalfEven((newWidth - SIZE) / 2);
  const top = roundHalfEven((newHeight - SIZE) / 2);
  const input = new Float32Array(3 * SIZE * SIZE);
  for (let c = 0; c < 3; c++)
    for (let y = 0; y < SIZE; y++)
      for (let x = 0; x < SIZE; x++) {
        const value = pixels[((y + top) * newWidth + x + left) * 3 + c] / 255;
        input[(c * SIZE + y) * SIZE + x] = (value - MEAN[c]) / STD[c];
      }
  return input;
}

// The photo's pixels, turned upright, on white where it is transparent.
export async function readPixels(blob) {
  const bitmap = await createImageBitmap(blob, { imageOrientation: "from-image" });
  const shrink = Math.min(1, Math.sqrt(16e6 / (bitmap.width * bitmap.height))); // phones limit canvas size
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * shrink);
  canvas.height = Math.round(bitmap.height * shrink);
  const context = canvas.getContext("2d", { willReadFrequently: true });
  context.fillStyle = "#fff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return context.getImageData(0, 0, canvas.width, canvas.height);
}

export function softmax(logits) {
  const max = Math.max(...logits);
  const scores = Array.from(logits, (x) => Math.exp(x - max));
  const sum = scores.reduce((a, b) => a + b, 0);
  return scores.map((x) => x / sum);
}
