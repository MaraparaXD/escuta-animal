import React from 'react';
import { Tabs } from 'expo-router';
import Ionicons from '@expo/vector-icons/Ionicons';
import { useWindowDimensions } from 'react-native';
import { usePalette } from '../../ui';

export default function TabsLayout() {
  const p = usePalette(); const {width} = useWindowDimensions();
  const icons: Record<string, React.ComponentProps<typeof Ionicons>['name']> = {index: 'mic-outline', history: 'albums-outline', explore: 'leaf-outline', settings: 'options-outline'};
  return <Tabs screenOptions={({route}) => ({headerShown: route.name !== 'index', headerStyle: {backgroundColor: p.bg}, headerTintColor: p.ink, headerShadowVisible: false,
    tabBarActiveTintColor: p.accent, tabBarInactiveTintColor: p.muted, tabBarStyle: {backgroundColor: p.surface, borderTopColor: p.line}, tabBarPosition: width >= 900 ? 'left' : 'bottom',
    tabBarIcon: ({color, size}) => <Ionicons accessible={false} name={icons[route.name]} size={size} color={typeof color === 'string' ? color : p.accent}/>,
  })}>
    <Tabs.Screen name="index" options={{title: 'Escutar'}}/>
    <Tabs.Screen name="history" options={{title: 'Histórico'}}/>
    <Tabs.Screen name="explore" options={{title: 'Explorar'}}/>
    <Tabs.Screen name="settings" options={{title: 'Configurações'}}/>
  </Tabs>;
}
