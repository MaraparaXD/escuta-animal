import type { ConfigContext, ExpoConfig } from 'expo/config';

export default ({config}: ConfigContext): ExpoConfig => {
  const preview = process.env.ESCUTA_LOCAL_PREVIEW === 'true';
  const plugins = (config.plugins || []).filter(plugin => {
    const name = typeof plugin === 'string' ? plugin : plugin[0];
    return name !== 'expo-build-properties' && name !== './plugins/with-preview-signing';
  });
  return {
    ...config,
    name: 'Escuta', slug: 'escuta-bioacustica',
    android: {...config.android, versionCode: 4},
    plugins: [
      ...plugins,
      ['expo-build-properties', {android: {usesCleartextTraffic: preview}}],
      './plugins/with-preview-signing',
    ],
  };
};
