/* Regression for Expo 58 multipart uploads. Requires the local API and WAV/M4A
 * fixture paths as arguments. Uses the installed RN FormData and Expo encoder;
 * only the native filesystem bridge is replaced with Node disk reads.
 * This does not replace a test on an Android device.
 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { createRequire } = require('node:module');
const { fileURLToPath, pathToFileURL } = require('node:url');

const root = path.resolve(__dirname, '..');
const mobile = path.join(root, 'apps/mobile');
const localRequire = createRequire(path.join(mobile, 'package.json'));
const ts = localRequire('typescript');
const babel = localRequire('@babel/core');
const context = vm.createContext({
  Blob, TextEncoder, Uint8Array, URL, AbortController, Error,
  setTimeout, clearTimeout, console, __DEV__: false,
  process: { env: { EXPO_PUBLIC_API_URL: process.env.EXPO_PUBLIC_API_URL || 'http://127.0.0.1:8000' } },
});

function evaluate(filename, requires = {}, flow = false) {
  const source = fs.readFileSync(filename, 'utf8');
  const code = flow ? babel.transformSync(source, {
    filename, configFile: false, babelrc: false,
    plugins: [localRequire.resolve('@babel/plugin-transform-flow-strip-types'),
      localRequire.resolve('@babel/plugin-transform-modules-commonjs')],
  }).code : ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const module = { exports: {} };
  const requireStub = (id) => {
    assert.ok(Object.hasOwn(requires, id), `Unmapped native dependency: ${id}`);
    return requires[id];
  };
  vm.runInContext(`(function(require, module, exports) {\n${code}\n})`, context, { filename })(
    requireStub, module, module.exports);
  return module.exports;
}

const rn = evaluate(path.join(mobile, 'node_modules/react-native/Libraries/Network/FormData.js'), {}, true);
const NativeFormData = rn.default || rn;
const expoPath = path.join(mobile, 'node_modules/expo/src');
evaluate(path.join(expoPath, 'winter/FormData.ts')).installFormDataPatch(NativeFormData);
context.FormData = NativeFormData;
const { convertFormDataAsync } = evaluate(path.join(expoPath, 'winter/fetch/convertFormData.ts'), {
  '../../utils/blobUtils': evaluate(path.join(expoPath, 'utils/blobUtils.ts')),
});

class NativeFileBridgeFixture {
  constructor(uri) {
    this.uri = uri;
    this.name = path.basename(fileURLToPath(uri));
    this.type = this.name.endsWith('.m4a') ? 'audio/mp4' : 'audio/wav';
  }
  async bytes() { return new Uint8Array(await fs.promises.readFile(fileURLToPath(this.uri))); }
}

const storage = new Map();
const sent = [];
async function transport(url, init = {}) {
  if (init.body instanceof NativeFormData) {
    const file = init.body.get('file');
    assert.ok(file instanceof NativeFileBridgeFixture);
    assert.equal(init.body.get('consent'), 'true');
    const encoded = await convertFormDataAsync(init.body);
    sent.push({ name: file.name, bytes: encoded.body.length });
    init = { ...init, body: encoded.body,
      headers: { ...init.headers, 'Content-Type': `multipart/form-data; boundary=${encoded.boundary}` } };
  }
  return fetch(url, init);
}
const api = evaluate(path.join(mobile, 'src/api.ts'), {
  '@react-native-async-storage/async-storage': { getItem: async () => null },
  'expo-secure-store': {
    getItemAsync: async (key) => storage.get(key) || null,
    setItemAsync: async (key, value) => storage.set(key, value),
    deleteItemAsync: async (key) => storage.delete(key),
  },
  'expo-file-system': { File: NativeFileBridgeFixture },
  'expo/fetch': { fetch: transport },
  'react-native': { Platform: { OS: 'android' } },
});

async function main() {
  const fixtures = process.argv.slice(2).map((file) => path.resolve(file));
  assert.ok(fixtures.some((file) => file.endsWith('.wav')), 'Pass a WAV fixture');
  assert.ok(fixtures.some((file) => file.endsWith('.m4a')), 'Pass an M4A fixture');
  const legacy = new NativeFormData();
  legacy.append('file', { uri: pathToFileURL(fixtures[0]).href, name: 'old.wav', type: 'audio/wav' });
  await assert.rejects(convertFormDataAsync(legacy), /Unsupported FormDataPart implementation/);
  // An installed app can retain a token after the server database is reset.
  // The first authenticated request must transparently create a new session.
  storage.set('escuta-session', 'expired-session-regression');
  await api.initialize();
  const uploads = [];
  try {
    for (const fixture of fixtures) {
      const result = await api.upload({ uri: pathToFileURL(fixture).href,
        name: path.basename(fixture), mimeType: fixture.endsWith('.m4a') ? 'audio/mp4' : 'audio/wav' });
      assert.ok(result.id);
      assert.ok(result.duration > 0.5, JSON.stringify(result));
      const audio = await api.audioSource(result.id);
      const response = await fetch(audio.uri, { headers: audio.headers });
      assert.equal(response.status, 200);
      const bytes = Buffer.from(await response.arrayBuffer());
      assert.equal(bytes.subarray(0, 4).toString(), 'RIFF');
      uploads.push({ file: path.basename(fixture), duration: result.duration, playbackBytes: bytes.length });
    }
  } finally {
    if (storage.size) await api.deleteSession();
  }
  const report = { version: localRequire('./package.json').version,
    legacyErrorReproduced: true, expiredSessionRecovered: true,
    uploads, multipart: sent, sessionDeleted: storage.size === 0,
    scope: 'Actual app API, RN FormData, Expo encoder and live backend; simulated native filesystem bridge. No physical device.' };
  fs.mkdirSync(path.join(root, 'artifacts'), { recursive: true });
  fs.writeFileSync(path.join(root, 'artifacts/native-upload-regression.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
}
main().catch((error) => { console.error(error); process.exitCode = 1; });
