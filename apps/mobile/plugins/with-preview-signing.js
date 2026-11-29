const {withAppBuildGradle} = require('expo/config-plugins');

// Credentials are supplied by the local build process and never written to native source.
module.exports = config => withAppBuildGradle(config, current => {
  if (process.env.ESCUTA_LOCAL_PREVIEW !== 'true') return current;
  const anchor = 'signingConfigs {';
  if (!current.modResults.contents.includes(anchor)) throw new Error('Android signing template changed.');
  if (!current.modResults.contents.includes('escutaPreview {')) {
    current.modResults.contents = current.modResults.contents.replace(anchor, `${anchor}
        escutaPreview {
            storeFile file(System.getenv("ESCUTA_KEYSTORE_PATH"))
            storePassword System.getenv("ESCUTA_KEYSTORE_PASSWORD")
            keyAlias "escuta-preview"
            keyPassword System.getenv("ESCUTA_KEYSTORE_PASSWORD")
        }
  `);
  }
  current.modResults.contents = current.modResults.contents.replace(/(release\s*\{[\s\S]*?signingConfig\s+)signingConfigs\.debug/, '$1signingConfigs.escutaPreview');
  if (!current.modResults.contents.includes('// Escuta Windows object paths')) {
    current.modResults.contents += `
// Escuta Windows object paths
android {
    defaultConfig {
        externalNativeBuild {
            cmake { arguments "-DCMAKE_OBJECT_PATH_MAX=128" }
        }
    }
}
`;
  }
  return current;
});
