import React from 'react';
import { Stack } from 'expo-router';
import { Providers } from '../Main';
import { usePalette } from '../ui';

function Navigator() {
  const p = usePalette();
  return <Stack screenOptions={{headerStyle: {backgroundColor: p.bg}, headerTintColor: p.ink, headerShadowVisible: false, contentStyle: {backgroundColor: p.bg}}}>
    <Stack.Screen name="(tabs)" options={{headerShown: false}}/>
    <Stack.Screen name="Record" options={{title: 'Nova escuta'}}/>
    <Stack.Screen name="Result" options={{title: 'Resultado'}}/>
    <Stack.Screen name="Species" options={{title: 'Espécie'}}/>
  </Stack>;
}
export default function RootLayout() { return <Providers><Navigator/></Providers>; }
