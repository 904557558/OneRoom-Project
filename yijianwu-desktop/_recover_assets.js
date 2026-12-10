const fs = require('node:fs');
const path = require('node:path');
const asar = require('@electron/asar');

const archive = process.argv[2];
if (!archive) {
  console.error('用法：node yijianwu-desktop/_recover_assets.js /path/to/resources/app.asar');
  process.exit(2);
}

const html = asar.extractFile(archive, 'game/index.html').toString('utf8');
const scripts = html.matchAll(/<script>([\s\S]*?)<\/script>/g);
const [three, loader] = Array.from(scripts, match => match[1]);
if (!three?.includes('Three.js Authors') || !loader?.includes('THREE.GLTFLoader = GLTFLoader')) {
  throw new Error('发布包游戏页面没有找到内嵌的 Three.js 和 GLTFLoader。');
}

const sheet = asar.extractFile(archive, 'game/fallback-sheet.webp');
if (sheet.toString('ascii', 0, 4) !== 'RIFF' || sheet.toString('ascii', 8, 12) !== 'WEBP') {
  throw new Error('发布包的角色图集不是 WebP。');
}

const outdoor = html.match(/\bvar OUT_IMG\s*=\s*(\{[^\n]+\});/);
const scenes = outdoor ? JSON.parse(outdoor[1]) : {};
const assets = new Map([
  ['three.min.js', three],
  ['GLTFLoader.js', loader],
  ['_sheet_q79.webp', sheet],
]);
for (const name of ['cafe', 'movie']) {
  const images = scenes[name];
  const image = Array.isArray(images) ? images[0] : images;
  const prefix = 'data:image/webp;base64,';
  if (typeof image === 'string' && image.startsWith(prefix)) {
    assets.set('_out_' + name + '.b64', image.slice(prefix.length));
  }
}

let modelCount = 0;
for (const member of asar.listPackage(archive)) {
  const glb = member.replaceAll('\\', '/').match(/^\/game\/glb\/([a-z]\w*\.glb)$/);
  // g3d* models belong to the larger catalog of the packaged version.
  if (!glb || glb[1].startsWith('g3d')) continue;
  const model = asar.extractFile(archive, 'game/glb/' + glb[1]);
  if (model.toString('ascii', 0, 4) !== 'glTF' || model.readUInt32LE(4) !== 2 || model.readUInt32LE(8) !== model.length) {
    throw new Error('无效的 GLB 模型：' + glb[1]);
  }
  assets.set('glb_new/' + glb[1], model);
  modelCount++;
}
if (modelCount === 0) throw new Error('发布包没有可恢复的家具模型。');

const destination = path.resolve(__dirname, '..', 'local-assets');
for (const [name, value] of assets) {
  const file = path.join(destination, name);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, value);
}

const modelerIcon = path.join(__dirname, 'modeler-app', 'build', 'icon.png');
if (!fs.existsSync(modelerIcon)) {
  fs.mkdirSync(path.dirname(modelerIcon), { recursive: true });
  fs.copyFileSync(path.join(__dirname, 'build', 'icon.png'), modelerIcon);
}
console.log('已恢复 ' + modelCount + ' 个 GLB、角色图集和渲染库到 ' + destination);
