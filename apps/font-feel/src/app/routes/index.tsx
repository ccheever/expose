import React from 'react';

import { useFonts, type FontWeight, type TextElementProps, type ViewStyle } from 'exact';
import { Pressable, ScrollView, Text, View } from 'exact/app';

import {
  EXCITING_LILT_FAMILY,
  EXCITING_LILT_SEMIBOLD_FAMILY,
  EXPOSURE_SANS_FAMILIES,
  excitingLiltAsset,
  excitingLiltSemiboldAsset,
  exposureSansBoldAsset,
  exposureSansMediumAsset,
  exposureSansRegularAsset,
  exposureSansSemiboldAsset,
} from '../../fonts.js';

export const screen = {
  title: 'Typeface in Context',
};

type PreviewScreen = 'lock' | 'home' | 'settings' | 'messages';

const previewScreens: ReadonlyArray<{ label: string; value: PreviewScreen }> = [
  { label: 'Lock', value: 'lock' },
  { label: 'Home', value: 'home' },
  { label: 'Settings', value: 'settings' },
  { label: 'Messages', value: 'messages' },
];

const colors = {
  ink: '#171816',
  muted: '#73766f',
  pale: '#f2f0ea',
  paper: '#fbfaf6',
  rule: '#deddd6',
  blue: '#3974d9',
  coral: '#ef6a55',
  green: '#4b9b72',
  butter: '#f5d56f',
  lilac: '#a999d6',
  midnight: '#10131e',
} as const;

const screenFill: ViewStyle = {
  flex: 1,
  minHeight: 0,
  width: '100%',
  overflow: 'hidden',
};

// @ref LLP 0092#where-the-character-goes-instead — the sans carries repeated UI text.
function SansText({ style, ...props }: TextElementProps): React.ReactElement {
  const weight = numericFontWeight(style?.fontWeight);
  const family = weight >= 700
    ? EXPOSURE_SANS_FAMILIES.bold
    : weight >= 600
      ? EXPOSURE_SANS_FAMILIES.semibold
      : weight >= 500
        ? EXPOSURE_SANS_FAMILIES.medium
        : EXPOSURE_SANS_FAMILIES.regular;

  return <Text {...props} style={{ ...style, fontFamily: `"${family}"`, fontWeight: 'normal' }} />;
}

// @ref LLP 0159#where-it-is-used — Lilt is kept to display moments and marks.
// Lilt is Bold unless a weight below 650 asks for its Semibold, which sets the
// clock and the large numerals.
function LiltText({ style, ...props }: TextElementProps): React.ReactElement {
  const semibold = style?.fontWeight !== undefined && numericFontWeight(style.fontWeight) < 650;
  const family = semibold ? EXCITING_LILT_SEMIBOLD_FAMILY : EXCITING_LILT_FAMILY;
  return <Text {...props} style={{ ...style, fontFamily: family, fontWeight: 'normal' }} />;
}

function numericFontWeight(weight: FontWeight | undefined): number {
  if (weight === 'bold') return 700;
  if (weight === 'normal' || weight === undefined) return 400;
  const numericWeight = Number(weight);
  return Number.isFinite(numericWeight) ? numericWeight : 400;
}

export default function TypefaceInContextRoute(): React.ReactElement {
  const [fontsLoaded, fontError] = useFonts({
    [EXPOSURE_SANS_FAMILIES.regular]: { source: exposureSansRegularAsset, display: 'block' },
    [EXPOSURE_SANS_FAMILIES.medium]: { source: exposureSansMediumAsset, display: 'block' },
    [EXPOSURE_SANS_FAMILIES.semibold]: { source: exposureSansSemiboldAsset, display: 'block' },
    [EXPOSURE_SANS_FAMILIES.bold]: { source: exposureSansBoldAsset, display: 'block' },
    [EXCITING_LILT_FAMILY]: { source: excitingLiltAsset, display: 'block' },
    [EXCITING_LILT_SEMIBOLD_FAMILY]: { source: excitingLiltSemiboldAsset, display: 'block' },
  });
  const [activeScreen, setActiveScreen] = React.useState<PreviewScreen>('lock');
  const [messageThreadOpen, setMessageThreadOpen] = React.useState(false);
  const [sentReply, setSentReply] = React.useState(false);

  React.useEffect(() => {
    if (fontError) {
      console.error('[TypefaceInContext] bundled font load failed', fontError);
    }
  }, [fontError]);

  if (!fontsLoaded) {
    return (
      <View
        testID={fontError ? 'font-preview-load-error' : 'font-preview-loading'}
        style={{ ...screenFill, backgroundColor: colors.midnight }}
      />
    );
  }

  const showScreen = (nextScreen: PreviewScreen): void => {
    setActiveScreen(nextScreen);
    if (nextScreen !== 'messages') setMessageThreadOpen(false);
  };

  return (
    <View
      testID="typeface-in-context"
      style={{
        ...screenFill,
        minHeight: '100%',
        alignItems: 'center',
        backgroundColor: '#292b29',
      }}
    >
      <View
        testID="phone-preview"
        safeArea={{ regions: 'container', top: 'additive', bottom: 'additive' }}
        style={{
          flex: 1,
          minHeight: 0,
          width: '100%',
          maxWidth: 430,
          backgroundColor: '#000000',
          overflow: 'hidden',
          shadowColor: '#000000',
          shadowOffset: { width: 0, height: 20 },
          shadowOpacity: 0.32,
          shadowRadius: 34,
        }}
      >
        <View style={{ flex: 1, minHeight: 0 }}>
          {activeScreen === 'lock' ? <LockScreen onOpen={() => showScreen('home')} /> : null}
          {activeScreen === 'home' ? (
            <HomeScreen
              onOpenMessages={() => showScreen('messages')}
              onOpenSettings={() => showScreen('settings')}
            />
          ) : null}
          {activeScreen === 'settings' ? <SettingsScreen /> : null}
          {activeScreen === 'messages' ? (
            <MessagesScreen
              threadOpen={messageThreadOpen}
              sentReply={sentReply}
              onOpenThread={() => setMessageThreadOpen(true)}
              onCloseThread={() => setMessageThreadOpen(false)}
              onSend={() => setSentReply(true)}
            />
          ) : null}
        </View>
        <ScreenSwitcher activeScreen={activeScreen} onSelect={showScreen} />
      </View>
    </View>
  );
}

function ScreenSwitcher({
  activeScreen,
  onSelect,
}: {
  activeScreen: PreviewScreen;
  onSelect: (screen: PreviewScreen) => void;
}): React.ReactElement {
  return (
    <View
      testID="screen-switcher"
      style={{
        flexDirection: 'row',
        gap: 4,
        paddingTop: 8,
        paddingHorizontal: 8,
        paddingBottom: 9,
        backgroundColor: '#0f100f',
        borderTopWidth: 1,
        borderTopColor: '#292b29',
      }}
    >
      {previewScreens.map((item) => {
        const selected = item.value === activeScreen;
        return (
          <Pressable
            key={item.value}
            testID={`show-${item.value}-screen`}
            accessibilityRole="button"
            accessibilityLabel={`Show ${item.label} screen`}
            onPress={() => onSelect(item.value)}
            style={{
              flex: 1,
              alignItems: 'center',
              gap: 5,
              paddingVertical: 7,
              borderRadius: 11,
              backgroundColor: selected ? '#292c29' : 'transparent',
            }}
          >
            <View
              style={{
                width: selected ? 18 : 5,
                height: 5,
                borderRadius: 3,
                backgroundColor: selected ? colors.butter : '#646761',
              }}
            />
            <SansText
              style={{
                color: selected ? '#ffffff' : '#a5a8a1',
                fontSize: 11,
                lineHeight: 13,
                fontWeight: selected ? 650 : 500,
              }}
            >
              {item.label}
            </SansText>
          </Pressable>
        );
      })}
    </View>
  );
}

function StatusBar({ tone = 'dark' }: { tone?: 'dark' | 'light' }): React.ReactElement {
  const foreground = tone === 'light' ? '#ffffff' : colors.ink;
  return (
    <View
      style={{
        height: 36,
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        paddingHorizontal: 20,
      }}
    >
      <SansText style={{ color: foreground, fontSize: 14, lineHeight: 17, fontWeight: 650 }}>
        9:41
      </SansText>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 7 }}>
        <SignalIcon color={foreground} />
        <WifiIcon color={foreground} />
        <BatteryIcon color={foreground} />
      </View>
    </View>
  );
}

function SignalIcon({ color }: { color: string }): React.ReactElement {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'flex-end', gap: 2, height: 12 }}>
      {[4, 6, 9, 12].map((height) => (
        <View key={height} style={{ width: 3, height, borderRadius: 2, backgroundColor: color }} />
      ))}
    </View>
  );
}

function WifiIcon({ color }: { color: string }): React.ReactElement {
  return (
    <View style={{ width: 17, height: 13, alignItems: 'center', justifyContent: 'flex-end' }}>
      <View
        style={{
          position: 'absolute',
          top: 1,
          width: 15,
          height: 8,
          borderTopWidth: 2,
          borderColor: color,
          borderRadius: 10,
        }}
      />
      <View
        style={{
          position: 'absolute',
          top: 5,
          width: 9,
          height: 6,
          borderTopWidth: 2,
          borderColor: color,
          borderRadius: 8,
        }}
      />
      <View style={{ width: 3, height: 3, borderRadius: 2, backgroundColor: color }} />
    </View>
  );
}

function BatteryIcon({ color }: { color: string }): React.ReactElement {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 1 }}>
      <View
        style={{
          width: 22,
          height: 11,
          borderWidth: 1,
          borderColor: color,
          borderRadius: 3,
          padding: 2,
        }}
      >
        <View style={{ flex: 1, width: '78%', borderRadius: 1, backgroundColor: color }} />
      </View>
      <View style={{ width: 2, height: 5, borderRadius: 1, backgroundColor: color }} />
    </View>
  );
}

function LockScreen({ onOpen }: { onOpen: () => void }): React.ReactElement {
  return (
    <View
      testID="lock-screen"
      style={{
        ...screenFill,
        backgroundColor: '#1f433c',
        backgroundImage: 'linear-gradient(155deg, #e9b69c, #575b8f)',
      }}
    >
      <View
        style={{
          position: 'absolute',
          top: 96,
          right: -90,
          width: 280,
          height: 280,
          borderRadius: 140,
          backgroundColor: '#ee775b',
          opacity: 0.5,
        }}
      />
      <View
        style={{
          position: 'absolute',
          bottom: 80,
          left: -110,
          width: 310,
          height: 310,
          borderRadius: 155,
          backgroundColor: '#214c48',
          opacity: 0.72,
        }}
      />
      <StatusBar tone="light" />
      <View style={{ alignItems: 'center', paddingTop: 26 }}>
        <View
          style={{
            width: 27,
            height: 20,
            borderWidth: 2,
            borderColor: '#ffffff',
            borderRadius: 6,
            marginBottom: 9,
          }}
        >
          <View
            style={{
              position: 'absolute',
              top: -11,
              left: 6,
              width: 11,
              height: 12,
              borderWidth: 2,
              borderColor: '#ffffff',
              borderRadius: 7,
              backgroundColor: 'transparent',
            }}
          />
        </View>
        <SansText style={{ color: '#ffffff', fontSize: 17, lineHeight: 21, fontWeight: 550 }}>
          Sunday, September 14
        </SansText>
        <LiltText
          testID="lock-time"
          style={{ color: '#ffffff', fontSize: 86, lineHeight: 94, letterSpacing: -2.5, fontWeight: '600' }}
        >
          9:41
        </LiltText>
      </View>

      <View style={{ flex: 1, justifyContent: 'flex-end', paddingHorizontal: 14, paddingBottom: 16 }}>
        <View style={{ gap: 9 }}>
          <NotificationCard
            app="Messages"
            mark="M"
            title="Maya"
            time="now"
            body="Dinner at Bar Corvo at seven? I saved us the window table."
            markColor={colors.green}
          />
          <NotificationCard
            app="Calendar"
            mark="C"
            title="Typography review"
            time="in 20 min"
            body="Studio 2 · Bring the phone specimens"
            markColor={colors.coral}
          />
        </View>
        <Pressable
          testID="unlock-phone"
          accessibilityRole="button"
          accessibilityLabel="Open home screen"
          onPress={onOpen}
          style={{ alignItems: 'center', paddingTop: 21, paddingBottom: 3, gap: 9 }}
        >
          <SansText style={{ color: '#ffffff', fontSize: 13, lineHeight: 16, fontWeight: 550 }}>
            Tap to open
          </SansText>
          <View style={{ width: 126, height: 5, borderRadius: 3, backgroundColor: '#ffffff' }} />
        </Pressable>
      </View>
    </View>
  );
}

function NotificationCard({
  app,
  mark,
  title,
  time,
  body,
  markColor,
}: {
  app: string;
  mark: string;
  title: string;
  time: string;
  body: string;
  markColor: string;
}): React.ReactElement {
  return (
    <View
      style={{
        borderRadius: 20,
        backgroundColor: '#f9f8f0e8',
        paddingHorizontal: 14,
        paddingVertical: 12,
        gap: 7,
        backdropBlur: 18,
      }}
    >
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 7 }}>
        <View
          style={{
            width: 22,
            height: 22,
            alignItems: 'center',
            justifyContent: 'center',
            borderRadius: 7,
            backgroundColor: markColor,
          }}
        >
          <LiltText style={{ color: '#ffffff', fontSize: 17, lineHeight: 19 }}>{mark}</LiltText>
        </View>
        <SansText style={{ flex: 1, color: '#50534e', fontSize: 12, lineHeight: 15, fontWeight: 650 }}>
          {app}
        </SansText>
        <SansText style={{ color: '#747770', fontSize: 12, lineHeight: 15 }}>{time}</SansText>
      </View>
      <View style={{ gap: 2 }}>
        <SansText style={{ color: colors.ink, fontSize: 15, lineHeight: 18, fontWeight: '700' }}>
          {title}
        </SansText>
        <SansText style={{ color: '#30332f', fontSize: 14, lineHeight: 18, fontWeight: 450 }}>
          {body}
        </SansText>
      </View>
    </View>
  );
}

const homeApps: ReadonlyArray<{
  label: string;
  mark: string;
  color: string;
  target?: 'messages' | 'settings';
}> = [
  { label: 'Messages', mark: 'M', color: '#4da46d', target: 'messages' },
  { label: 'Calendar', mark: '14', color: '#f7f4ec' },
  { label: 'Photos', mark: 'P', color: '#dd695d' },
  { label: 'Camera', mark: 'C', color: '#353735' },
  { label: 'Weather', mark: 'W', color: '#5d91de' },
  { label: 'Maps', mark: 'A', color: '#92b77c' },
  { label: 'Notes', mark: 'N', color: '#e7c653' },
  { label: 'Settings', mark: 'S', color: '#777d82', target: 'settings' },
];

function HomeScreen({
  onOpenMessages,
  onOpenSettings,
}: {
  onOpenMessages: () => void;
  onOpenSettings: () => void;
}): React.ReactElement {
  return (
    <View
      testID="home-screen"
      style={{
        ...screenFill,
        backgroundColor: '#e9d6ad',
        backgroundImage: 'linear-gradient(155deg, #e6b982, #6d8d7b)',
      }}
    >
      <View
        style={{
          position: 'absolute',
          top: 110,
          left: -100,
          width: 280,
          height: 280,
          borderRadius: 140,
          backgroundColor: '#c75d50',
          opacity: 0.46,
        }}
      />
      <View
        style={{
          position: 'absolute',
          bottom: 50,
          right: -95,
          width: 300,
          height: 300,
          borderRadius: 150,
          backgroundColor: '#25443e',
          opacity: 0.62,
        }}
      />
      <StatusBar tone="light" />
      <View style={{ flex: 1, paddingHorizontal: 18, paddingTop: 10, paddingBottom: 12 }}>
        <View
          style={{
            borderRadius: 25,
            paddingHorizontal: 20,
            paddingVertical: 18,
            backgroundColor: '#f7f0d9df',
            backdropBlur: 18,
            gap: 4,
          }}
        >
          <View style={{ flexDirection: 'row', alignItems: 'flex-start' }}>
            <View style={{ flex: 1, gap: 3 }}>
              <SansText
                style={{ color: '#39423c', fontSize: 12, lineHeight: 15, fontWeight: '700', letterSpacing: 0.8 }}
              >
                SAN FRANCISCO
              </SansText>
              <LiltText style={{ color: '#202722', fontSize: 30, lineHeight: 35, letterSpacing: -0.3 }}>
                Good afternoon
              </LiltText>
              <SansText style={{ color: '#525a54', fontSize: 14, lineHeight: 18 }}>
                Clear skies until sunset
              </SansText>
            </View>
            <LiltText style={{ color: '#202722', fontSize: 52, lineHeight: 58, letterSpacing: -1.5, fontWeight: '600' }}>
              72°
            </LiltText>
          </View>
        </View>

        <View
          testID="home-app-grid"
          style={{
            flexDirection: 'row',
            flexWrap: 'wrap',
            justifyContent: 'space-between',
            rowGap: 18,
            paddingTop: 28,
            paddingHorizontal: 5,
          }}
        >
          {homeApps.map((app) => (
            <HomeApp
              key={app.label}
              {...app}
              onPress={
                app.target === 'messages'
                  ? onOpenMessages
                  : app.target === 'settings'
                    ? onOpenSettings
                    : undefined
              }
            />
          ))}
        </View>

        <View style={{ flex: 1, minHeight: 10 }} />
        <View style={{ flexDirection: 'row', alignSelf: 'center', gap: 5, paddingBottom: 10 }}>
          <View style={{ width: 16, height: 5, borderRadius: 3, backgroundColor: '#ffffff' }} />
          <View style={{ width: 5, height: 5, borderRadius: 3, backgroundColor: '#ffffff88' }} />
        </View>
        <View
          style={{
            flexDirection: 'row',
            justifyContent: 'space-around',
            borderRadius: 28,
            paddingHorizontal: 12,
            paddingVertical: 12,
            backgroundColor: '#f4f0df91',
            backdropBlur: 20,
          }}
        >
          <MiniAppIcon mark="P" color="#4f846d" />
          <MiniAppIcon mark="B" color="#e8e1cd" ink="#345262" />
          <MiniAppIcon mark="M" color="#4da46d" onPress={onOpenMessages} />
          <MiniAppIcon mark="R" color="#be6857" />
        </View>
      </View>
    </View>
  );
}

function HomeApp({
  label,
  mark,
  color,
  onPress,
}: {
  label: string;
  mark: string;
  color: string;
  onPress?: () => void;
}): React.ReactElement {
  const paleIcon = color === '#f7f4ec';
  return (
    <Pressable
      testID={`home-app-${label.toLowerCase()}`}
      accessibilityRole="button"
      accessibilityLabel={`Open ${label}`}
      onPress={onPress}
      disabled={!onPress}
      style={{ width: '23%', alignItems: 'center', gap: 6 }}
    >
      <View
        style={{
          width: 60,
          height: 60,
          alignItems: 'center',
          justifyContent: 'center',
          borderRadius: 17,
          backgroundColor: color,
          shadowColor: '#27302c',
          shadowOffset: { width: 0, height: 5 },
          shadowOpacity: 0.18,
          shadowRadius: 8,
        }}
      >
        <LiltText
          style={{ color: paleIcon ? colors.coral : '#ffffff', fontSize: mark.length > 1 ? 22 : 29, lineHeight: 32 }}
        >
          {mark}
        </LiltText>
      </View>
      <SansText
        numberOfLines={1}
        style={{ color: '#ffffff', fontSize: 12, lineHeight: 15, fontWeight: '600', textAlign: 'center' }}
      >
        {label}
      </SansText>
    </Pressable>
  );
}

function MiniAppIcon({
  mark,
  color,
  ink = '#ffffff',
  onPress,
}: {
  mark: string;
  color: string;
  ink?: string;
  onPress?: () => void;
}): React.ReactElement {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${mark} app`}
      onPress={onPress}
      disabled={!onPress}
      style={{ width: 51, height: 51, borderRadius: 15, alignItems: 'center', justifyContent: 'center', backgroundColor: color }}
    >
      <LiltText style={{ color: ink, fontSize: 25, lineHeight: 29 }}>{mark}</LiltText>
    </Pressable>
  );
}

function SettingsScreen(): React.ReactElement {
  const [airplaneMode, setAirplaneMode] = React.useState(false);
  const [bluetooth, setBluetooth] = React.useState(true);

  return (
    <View testID="settings-screen" style={{ ...screenFill, backgroundColor: colors.pale }}>
      <StatusBar />
      <View style={{ paddingHorizontal: 18, paddingTop: 9, paddingBottom: 12 }}>
        <SansText style={{ color: colors.ink, fontSize: 35, lineHeight: 41, fontWeight: 740, letterSpacing: -1.1 }}>
          Settings
        </SansText>
      </View>
      <ScrollView
        testID="settings-scroll"
        style={{ flex: 1, minHeight: 0, width: '100%' }}
        showsVerticalScrollIndicator={false}
      >
        <View style={{ gap: 22, paddingHorizontal: 14, paddingBottom: 28 }}>
          <View
            style={{
              flexDirection: 'row',
              alignItems: 'center',
              gap: 13,
              padding: 14,
              borderRadius: 17,
              backgroundColor: colors.paper,
            }}
          >
            <View
              style={{
                width: 57,
                height: 57,
                borderRadius: 29,
                alignItems: 'center',
                justifyContent: 'center',
                backgroundColor: colors.lilac,
              }}
            >
              <LiltText style={{ color: '#ffffff', fontSize: 28, lineHeight: 32 }}>A</LiltText>
            </View>
            <View style={{ flex: 1, gap: 2 }}>
              <SansText style={{ color: colors.ink, fontSize: 19, lineHeight: 23, fontWeight: 680 }}>
                Alex Chen
              </SansText>
              <SansText style={{ color: colors.muted, fontSize: 13, lineHeight: 17 }}>
                Account, cloud, media & purchases
              </SansText>
            </View>
            <Chevron color="#a2a49e" />
          </View>

          <SettingsGroup label="Connections">
            <SettingsRow icon="A" iconColor="#f19b4d" label="Airplane Mode" last={false}>
              <Switch value={airplaneMode} onPress={() => setAirplaneMode((value) => !value)} />
            </SettingsRow>
            <SettingsRow icon="W" iconColor={colors.blue} label="Wi-Fi" value="Studio North" />
            <SettingsRow icon="B" iconColor={colors.blue} label="Bluetooth" last>
              <Switch value={bluetooth} onPress={() => setBluetooth((value) => !value)} />
            </SettingsRow>
          </SettingsGroup>

          <SettingsGroup label="System">
            <SettingsRow icon="N" iconColor={colors.coral} label="Notifications" />
            <SettingsRow icon="S" iconColor="#da5970" label="Sounds & Haptics" />
            <SettingsRow icon="F" iconColor="#6d62a6" label="Focus" />
            <SettingsRow icon="T" iconColor="#71777a" label="Screen Time" last />
          </SettingsGroup>

          <View style={{ gap: 7 }}>
            <SansText
              style={{
                color: colors.muted,
                fontSize: 12,
                lineHeight: 15,
                fontWeight: 650,
                letterSpacing: 0.8,
                paddingLeft: 5,
              }}
            >
              TYPEFACES IN THIS PREVIEW
            </SansText>
            <View style={{ borderRadius: 17, backgroundColor: colors.paper, overflow: 'hidden' }}>
              <View style={{ paddingHorizontal: 16, paddingVertical: 15, gap: 4 }}>
                <SansText style={{ color: colors.ink, fontSize: 17, lineHeight: 21, fontWeight: 650 }}>
                  Exposure Sans Original 03
                </SansText>
                <SansText style={{ color: colors.muted, fontSize: 13, lineHeight: 17 }}>
                  Regular–Bold · build 0.003 · interface text
                </SansText>
              </View>
              <View style={{ height: 1, marginLeft: 16, backgroundColor: colors.rule }} />
              <View style={{ paddingHorizontal: 16, paddingVertical: 15, gap: 4 }}>
                <LiltText style={{ color: colors.ink, fontSize: 23, lineHeight: 28 }}>
                  Exciting Lilt
                </LiltText>
                <SansText style={{ color: colors.muted, fontSize: 13, lineHeight: 17 }}>
                  Build 0.004 · display moments
                </SansText>
              </View>
            </View>
          </View>
        </View>
      </ScrollView>
    </View>
  );
}

function SettingsGroup({ label, children }: { label: string; children: React.ReactNode }): React.ReactElement {
  return (
    <View style={{ gap: 7 }}>
      <SansText
        style={{
          color: colors.muted,
          fontSize: 12,
          lineHeight: 15,
          fontWeight: 650,
          letterSpacing: 0.8,
          paddingLeft: 5,
        }}
      >
        {label.toUpperCase()}
      </SansText>
      <View style={{ borderRadius: 17, backgroundColor: colors.paper, overflow: 'hidden' }}>{children}</View>
    </View>
  );
}

function SettingsRow({
  icon,
  iconColor,
  label,
  value,
  last = false,
  children,
}: {
  icon: string;
  iconColor: string;
  label: string;
  value?: string;
  last?: boolean;
  children?: React.ReactNode;
}): React.ReactElement {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', minHeight: 50, paddingLeft: 12 }}>
      <View
        style={{
          width: 29,
          height: 29,
          borderRadius: 8,
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: iconColor,
        }}
      >
        <LiltText style={{ color: '#ffffff', fontSize: 17, lineHeight: 19 }}>{icon}</LiltText>
      </View>
      <View
        style={{
          flex: 1,
          minHeight: 50,
          flexDirection: 'row',
          alignItems: 'center',
          gap: 8,
          marginLeft: 11,
          paddingRight: 13,
          borderBottomWidth: last ? 0 : 1,
          borderBottomColor: colors.rule,
        }}
      >
        <SansText style={{ flex: 1, color: colors.ink, fontSize: 16, lineHeight: 20, fontWeight: 520 }}>
          {label}
        </SansText>
        {value ? <SansText style={{ color: colors.muted, fontSize: 15, lineHeight: 19 }}>{value}</SansText> : null}
        {children ?? <Chevron color="#a2a49e" />}
      </View>
    </View>
  );
}

function Switch({ value, onPress }: { value: boolean; onPress: () => void }): React.ReactElement {
  return (
    <Pressable
      testID={`switch-${value ? 'on' : 'off'}`}
      accessibilityRole="switch"
      accessibilityLabel={`${value ? 'On' : 'Off'} toggle`}
      onPress={onPress}
      style={{
        width: 48,
        height: 28,
        borderRadius: 14,
        justifyContent: 'center',
        paddingHorizontal: 3,
        backgroundColor: value ? colors.green : '#c9cbc6',
      }}
    >
      <View
        style={{
          alignSelf: value ? 'flex-end' : 'flex-start',
          width: 22,
          height: 22,
          borderRadius: 11,
          backgroundColor: '#ffffff',
          shadowColor: '#000000',
          shadowOffset: { width: 0, height: 1 },
          shadowOpacity: 0.18,
          shadowRadius: 2,
        }}
      />
    </Pressable>
  );
}

function Chevron({ color }: { color: string }): React.ReactElement {
  return (
    <View
      style={{
        width: 8,
        height: 8,
        borderTopWidth: 1.5,
        borderRightWidth: 1.5,
        borderTopColor: color,
        borderRightColor: color,
        transform: [{ rotate: '45deg' }],
      }}
    />
  );
}

const messageRows = [
  {
    name: 'Maya',
    mark: 'M',
    color: '#9d846e',
    time: '9:38',
    preview: 'Dinner at Bar Corvo at seven? I saved us the window table.',
    unread: true,
  },
  {
    name: 'Studio',
    mark: 'S',
    color: '#778e87',
    time: '8:14',
    preview: 'The new cuts are on the shared drive. Original 03 feels close.',
  },
  {
    name: 'Dad',
    mark: 'D',
    color: '#77849c',
    time: 'Sat',
    preview: 'Made it home. Call whenever you have a minute.',
  },
  {
    name: 'Nina & Jules',
    mark: 'N',
    color: '#b97066',
    time: 'Fri',
    preview: 'Three photos and one very serious restaurant recommendation.',
  },
] as const;

function MessagesScreen({
  threadOpen,
  sentReply,
  onOpenThread,
  onCloseThread,
  onSend,
}: {
  threadOpen: boolean;
  sentReply: boolean;
  onOpenThread: () => void;
  onCloseThread: () => void;
  onSend: () => void;
}): React.ReactElement {
  return threadOpen ? (
    <MessageThread sentReply={sentReply} onBack={onCloseThread} onSend={onSend} />
  ) : (
    <MessageList onOpenThread={onOpenThread} />
  );
}

function MessageList({ onOpenThread }: { onOpenThread: () => void }): React.ReactElement {
  return (
    <View testID="messages-screen" style={{ ...screenFill, backgroundColor: colors.paper }}>
      <StatusBar />
      <View style={{ paddingHorizontal: 18, paddingTop: 9, gap: 12 }}>
        <View style={{ flexDirection: 'row', alignItems: 'flex-end' }}>
          <SansText style={{ flex: 1, color: colors.ink, fontSize: 35, lineHeight: 41, fontWeight: 740, letterSpacing: -1.1 }}>
            Messages
          </SansText>
          <Pressable accessibilityRole="button" style={{ paddingBottom: 4 }}>
            <SansText style={{ color: colors.blue, fontSize: 15, lineHeight: 19, fontWeight: '600' }}>Edit</SansText>
          </Pressable>
        </View>
        <View
          style={{
            height: 36,
            flexDirection: 'row',
            alignItems: 'center',
            gap: 9,
            borderRadius: 11,
            paddingHorizontal: 11,
            backgroundColor: '#e8e7e1',
          }}
        >
          <SearchIcon color="#7e817a" />
          <SansText style={{ color: '#7e817a', fontSize: 15, lineHeight: 19 }}>Search</SansText>
        </View>
      </View>
      <ScrollView
        testID="message-list"
        style={{ flex: 1, minHeight: 0, width: '100%', marginTop: 12 }}
        showsVerticalScrollIndicator={false}
      >
        <View style={{ paddingLeft: 15, paddingBottom: 28 }}>
          {messageRows.map((message, index) => (
            <MessageRow
              key={message.name}
              {...message}
              last={index === messageRows.length - 1}
              onPress={index === 0 ? onOpenThread : undefined}
            />
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

function MessageRow({
  name,
  mark,
  color,
  time,
  preview,
  unread = false,
  last,
  onPress,
}: {
  name: string;
  mark: string;
  color: string;
  time: string;
  preview: string;
  unread?: boolean;
  last: boolean;
  onPress?: () => void;
}): React.ReactElement {
  return (
    <Pressable
      testID={`message-${name.toLowerCase().replaceAll(' ', '-')}`}
      accessibilityRole="button"
      accessibilityLabel={`Conversation with ${name}`}
      disabled={!onPress}
      onPress={onPress}
      style={{ flexDirection: 'row', minHeight: 80 }}
    >
      <View style={{ width: 72, alignItems: 'center', paddingTop: 8 }}>
        <View
          style={{
            width: 56,
            height: 56,
            alignItems: 'center',
            justifyContent: 'center',
            borderRadius: 28,
            backgroundColor: color,
          }}
        >
          <LiltText style={{ color: '#ffffff', fontSize: 27, lineHeight: 31 }}>{mark}</LiltText>
        </View>
      </View>
      <View
        style={{
          flex: 1,
          flexDirection: 'row',
          gap: 7,
          paddingTop: 10,
          paddingRight: 15,
          paddingBottom: 10,
          borderBottomWidth: last ? 0 : 1,
          borderBottomColor: colors.rule,
        }}
      >
        {unread ? <View style={{ width: 7, height: 7, borderRadius: 4, backgroundColor: colors.blue, marginTop: 7 }} /> : null}
        <View style={{ flex: 1, gap: 2 }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <SansText style={{ flex: 1, color: colors.ink, fontSize: 16, lineHeight: 20, fontWeight: unread ? 720 : 620 }}>
              {name}
            </SansText>
            <SansText style={{ color: colors.muted, fontSize: 12, lineHeight: 15 }}>{time}</SansText>
            <Chevron color="#a2a49e" />
          </View>
          <SansText numberOfLines={2} style={{ color: '#696c66', fontSize: 14, lineHeight: 18, fontWeight: 430 }}>
            {preview}
          </SansText>
        </View>
      </View>
    </Pressable>
  );
}

function MessageThread({
  sentReply,
  onBack,
  onSend,
}: {
  sentReply: boolean;
  onBack: () => void;
  onSend: () => void;
}): React.ReactElement {
  return (
    <View testID="message-thread" style={{ ...screenFill, backgroundColor: colors.paper }}>
      <StatusBar />
      <View
        style={{
          height: 61,
          flexDirection: 'row',
          alignItems: 'center',
          paddingHorizontal: 12,
          borderBottomWidth: 1,
          borderBottomColor: colors.rule,
        }}
      >
        <Pressable
          testID="messages-back"
          accessibilityRole="button"
          accessibilityLabel="Back to messages"
          onPress={onBack}
          style={{ width: 68, height: 48, flexDirection: 'row', alignItems: 'center', gap: 4 }}
        >
          <View
            style={{
              width: 10,
              height: 10,
              borderLeftWidth: 2,
              borderBottomWidth: 2,
              borderLeftColor: colors.blue,
              borderBottomColor: colors.blue,
              transform: [{ rotate: '45deg' }],
            }}
          />
          <SansText style={{ color: colors.blue, fontSize: 16, lineHeight: 20, fontWeight: 560 }}>12</SansText>
        </Pressable>
        <View style={{ flex: 1, alignItems: 'center', gap: 3 }}>
          <View
            style={{
              width: 31,
              height: 31,
              borderRadius: 16,
              alignItems: 'center',
              justifyContent: 'center',
              backgroundColor: '#9d846e',
            }}
          >
            <LiltText style={{ color: '#ffffff', fontSize: 17, lineHeight: 20 }}>M</LiltText>
          </View>
          <SansText style={{ color: colors.ink, fontSize: 11, lineHeight: 13, fontWeight: 620 }}>Maya</SansText>
        </View>
        <View style={{ width: 68 }} />
      </View>

      <ScrollView style={{ flex: 1, minHeight: 0, width: '100%' }} showsVerticalScrollIndicator={false}>
        <View style={{ gap: 6, paddingHorizontal: 12, paddingTop: 18, paddingBottom: 16 }}>
          <SansText style={{ color: colors.muted, fontSize: 11, lineHeight: 14, textAlign: 'center', marginBottom: 5 }}>
            Today 9:32 AM
          </SansText>
          <Bubble side="left">Are we still on for dinner tonight?</Bubble>
          <Bubble side="right">Absolutely. I have been thinking about that pasta all week.</Bubble>
          <Bubble side="left">Bar Corvo at seven? I saved us the window table.</Bubble>
          <Bubble side="right">Perfect. I will bring the type specimens too.</Bubble>
          <SansText style={{ color: colors.muted, fontSize: 11, lineHeight: 14, textAlign: 'right', paddingRight: 5 }}>
            Delivered
          </SansText>
          {sentReply ? <Bubble side="right">On my way. Save me a seat.</Bubble> : null}
        </View>
      </ScrollView>

      <View
        style={{
          flexDirection: 'row',
          alignItems: 'center',
          gap: 8,
          paddingHorizontal: 11,
          paddingTop: 8,
          paddingBottom: 10,
          borderTopWidth: 1,
          borderTopColor: colors.rule,
          backgroundColor: colors.paper,
        }}
      >
        <View
          style={{
            width: 31,
            height: 31,
            borderRadius: 16,
            borderWidth: 1,
            borderColor: '#b8bbb4',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <SansText style={{ color: '#777b74', fontSize: 20, lineHeight: 22, fontWeight: 450 }}>+</SansText>
        </View>
        <View
          style={{
            flex: 1,
            minHeight: 38,
            justifyContent: 'center',
            borderRadius: 19,
            borderWidth: 1,
            borderColor: '#c7c9c3',
            paddingHorizontal: 13,
          }}
        >
          <SansText style={{ color: '#8a8d87', fontSize: 14, lineHeight: 18 }}>
            {sentReply ? 'Message' : 'On my way. Save me a seat.'}
          </SansText>
        </View>
        <Pressable
          testID="send-message"
          accessibilityRole="button"
          accessibilityLabel="Send message"
          onPress={onSend}
          disabled={sentReply}
          style={{
            width: 38,
            height: 38,
            borderRadius: 19,
            alignItems: 'center',
            justifyContent: 'center',
            backgroundColor: sentReply ? '#aeb1ab' : colors.blue,
          }}
        >
          <SansText style={{ color: '#ffffff', fontSize: 19, lineHeight: 22, fontWeight: 720 }}>↑</SansText>
        </Pressable>
      </View>
    </View>
  );
}

function Bubble({ side, children }: { side: 'left' | 'right'; children: React.ReactNode }): React.ReactElement {
  const outgoing = side === 'right';
  return (
    <View
      style={{
        alignSelf: outgoing ? 'flex-end' : 'flex-start',
        maxWidth: '78%',
        borderRadius: 18,
        borderBottomRightRadius: outgoing ? 5 : 18,
        borderBottomLeftRadius: outgoing ? 18 : 5,
        paddingHorizontal: 13,
        paddingVertical: 9,
        backgroundColor: outgoing ? colors.blue : '#e6e5df',
      }}
    >
      <SansText style={{ color: outgoing ? '#ffffff' : colors.ink, fontSize: 15, lineHeight: 20, fontWeight: 460 }}>
        {children}
      </SansText>
    </View>
  );
}

function SearchIcon({ color }: { color: string }): React.ReactElement {
  return (
    <View style={{ width: 15, height: 15 }}>
      <View
        style={{
          width: 10,
          height: 10,
          borderRadius: 5,
          borderWidth: 1.5,
          borderColor: color,
        }}
      />
      <View
        style={{
          position: 'absolute',
          right: 1,
          bottom: 2,
          width: 6,
          height: 1.5,
          borderRadius: 1,
          backgroundColor: color,
          transform: [{ rotate: '45deg' }],
        }}
      />
    </View>
  );
}
