const os = require('node:os');
const path = require('node:path');

const appData = process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming');

module.exports = path.resolve(process.env.YIJIANWU_BRIDGE || path.join(appData, 'yijianwu', 'bridge'));
