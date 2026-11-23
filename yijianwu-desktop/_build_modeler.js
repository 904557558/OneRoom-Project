// 直接调用父目录的 electron-builder API 打包建模台工程（绕开 .bin 软链）
// 用法：node _build_modeler.js [all|nsis|portable|dir]
//   all      打 nsis + portable（默认）
//   nsis     只打安装版
//   portable 只打便携版
//   dir      只出解包目录（秒级，直接运行 dist/win-unpacked 里的 exe 验证）
const path = require('path');
const builder = require('./node_modules/electron-builder');

const mode = (process.argv[2] || 'all').toLowerCase();
const targets = mode === 'nsis' ? ['nsis']
  : mode === 'portable' ? ['portable']
  : mode === 'dir' ? ['dir']
  : ['nsis', 'portable'];

const projectDir = path.join(__dirname, 'modeler-app');
process.chdir(projectDir);

builder.build({
  win: targets,
  x64: true,
  config: {
    appId: 'com.yijianwu.modeler',
    productName: '一间屋建模台',
    copyright: 'Copyright © 2026',
    electronVersion: '28.3.3',
    npmRebuild: false,
    nodeGypRebuild: false,
    buildDependenciesFromSource: false,
    compression: 'normal',
    directories: { output: 'dist' },
    files: ['main.js', 'preload.js', 'game/**/*'],
    win: {
      icon: path.join(projectDir, 'build', 'icon.png'),
      signAndEditExecutable: false,
      target: targets.map(t => ({ target: t, arch: ['x64'] }))
    },
    nsis: {
      oneClick: false,
      perMachine: false,
      allowToChangeInstallationDirectory: true,
      createDesktopShortcut: false,
      createStartMenuShortcut: true,
      shortcutName: '一间屋建模台',
      language: '2052',
      useZip: true,
      differentialPackage: false
    },
    portable: { artifactName: '一间屋建模台-便携版-${version}.exe' }
  }
}).then(() => {
  console.log('MODELER_BUILD_OK mode=' + mode);
}).catch((e) => {
  console.error('MODELER_BUILD_FAIL', e && (e.stack || e.message || e));
  process.exitCode = 1;
});
