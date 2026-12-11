const fs = require('node:fs');
const path = require('node:path');
const bridgeDir = require('./bridge-path');

const queueFile = path.join(bridgeDir, 'command.json');
const sequenceFile = path.join(bridgeDir, 'command-sequence.json');
const lockDir = path.join(bridgeDir, '.command-lock');
const waiting = new Int32Array(new SharedArrayBuffer(4));

function readJson(file, fallback) {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (error) {
    if (error.code === 'ENOENT') return fallback;
    throw error;
  }
}

function removeEmptyLock() {
  try {
    fs.rmdirSync(lockDir);
  } catch (error) {
    if (!['ENOENT', 'ENOTEMPTY', 'EEXIST'].includes(error.code)) throw error;
  }
}

function releaseLock(owner) {
  try {
    fs.unlinkSync(path.join(lockDir, owner));
  } catch (error) {
    if (error.code === 'ENOENT') return;
    throw error;
  }
  removeEmptyLock();
}

function recoverAbandonedLock() {
  let owners;
  try {
    owners = fs.readdirSync(lockDir);
  } catch (error) {
    if (error.code === 'ENOENT') return;
    throw error;
  }
  if (owners.length === 0) {
    removeEmptyLock();
    return;
  }
  const match = /^([1-9]\d*)-/.exec(owners[0]);
  if (owners.length !== 1 || !match) return;
  try {
    process.kill(Number(match[1]), 0);
  } catch (error) {
    if (error.code === 'ESRCH') releaseLock(owners[0]);
    else if (error.code !== 'EPERM') throw error;
  }
}

function acquireLock() {
  fs.mkdirSync(bridgeDir, { recursive: true });
  const claim = fs.mkdtempSync(path.join(bridgeDir, '.command-claim-'));
  const owner = process.pid + '-' + path.basename(claim);
  try {
    // Publish the populated lock directory in one rename. An active lock is never empty.
    fs.writeFileSync(path.join(claim, owner), '');
    for (let attempt = 0; attempt < 40; attempt++) {
      try {
        fs.renameSync(claim, lockDir);
        return owner;
      } catch (error) {
        if (!['EEXIST', 'ENOTEMPTY', 'EPERM'].includes(error.code)) throw error;
        recoverAbandonedLock();
        Atomics.wait(waiting, 0, 0, 10);
      }
    }
    throw new Error('指令队列正忙');
  } finally {
    fs.rmSync(claim, { recursive: true, force: true });
  }
}

function editQueue(update) {
  const owner = acquireLock();
  try {
    const commands = readJson(queueFile, []);
    const sequence = readJson(sequenceFile, 0);
    if (!Array.isArray(commands) || !Number.isSafeInteger(sequence) || sequence < 0) {
      throw new Error('无效的指令队列');
    }
    const lastId = commands.reduce((max, command) => {
      const id = Number(command?.id);
      return Number.isSafeInteger(id) ? Math.max(max, id) : max;
    }, sequence);
    return update(commands, lastId);
  } finally {
    releaseLock(owner);
  }
}

function writeJson(file, data) {
  const tmp = file + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2), 'utf8');
  fs.renameSync(tmp, file);
}

function pushCommand(action, extra) {
  return editQueue((commands, lastId) => {
    if (lastId >= Number.MAX_SAFE_INTEGER) throw new Error('指令编号超出范围');
    const command = { ...extra, id: lastId + 1, action, ts: new Date().toISOString() };
    commands.push(command);
    writeJson(queueFile, commands.slice(-200));
    return command;
  });
}

function clearCommands() {
  editQueue((commands, lastId) => {
    // Keep the high-water mark before emptying the legacy array.
    writeJson(sequenceFile, lastId);
    writeJson(queueFile, []);
  });
}

module.exports = { pushCommand, clearCommands };
