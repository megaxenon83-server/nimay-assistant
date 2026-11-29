package no.nimay.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import no.nimay.app.ui.AppSettings
import no.nimay.app.ui.NimayHaptics
import no.nimay.app.ui.NimayIcons
import no.nimay.app.ui.components.NavItem
import no.nimay.app.ui.components.NimayNavBar
import no.nimay.app.ui.screens.ChatScreen
import no.nimay.app.ui.screens.HomeScreen
import no.nimay.app.ui.screens.SettingsScreen
import no.nimay.app.ui.screens.VoiceScreen
import no.nimay.app.ui.theme.NimayTheme
import no.nimay.app.voice.VoiceViewModel

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        // Edge-to-edge (§5.3). Mørk bakgrunn, lyse ikoner — alltid mørk standard.
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(Color.Transparent.toArgb()),
            navigationBarStyle = SystemBarStyle.dark(Color.Transparent.toArgb()),
        )
        super.onCreate(savedInstanceState)
        setContent {
            val settings = remember { AppSettings(applicationContext) }
            val haptics = remember { NimayHaptics(applicationContext) }
            NimayTheme(
                darkTheme = settings.darkTheme,
                reducedMotion = settings.reducedMotion,
            ) {
                NimayApp(settings = settings, haptics = haptics)
            }
        }
    }
}

private val navItems = listOf(
    NavItem("home", "Hjem", NimayIcons.Home),
    NavItem("chat", "Samtaler", NimayIcons.Chat),
    NavItem("settings", "Innstillinger", NimayIcons.Settings),
)

@Composable
private fun NimayApp(settings: AppSettings, haptics: NimayHaptics) {
    val colors = NimayTheme.colors
    val navController = rememberNavController()
    val voiceViewModel: VoiceViewModel = viewModel()
    val voiceState by voiceViewModel.state.collectAsState()

    val backStackEntry by navController.currentBackStackEntryAsState()
    val route = backStackEntry?.destination?.route ?: "home"
    val showNavBar = route != "voice"

    Column(
        Modifier
            .fillMaxSize()
            .background(colors.bg)
    ) {
        Box(Modifier.weight(1f)) {
            NavHost(navController = navController, startDestination = "home") {
                composable("home") {
                    LaunchedEffect(Unit) { voiceViewModel.refreshBrain() }
                    HomeScreen(
                        haptics = haptics,
                        hapticsEnabled = settings.haptics,
                        onTalk = { navController.navigate("voice") { launchSingleTop = true } },
                        onChat = { navController.navigate("chat") { launchSingleTop = true } },
                        demoMode = settings.demoMode,
                        handleliste = voiceState.family.shopping,
                        ferdige = voiceState.family.done,
                        onAddItem = { varer -> voiceViewModel.addShoppingItem(varer) },
                        onToggleDone = { vare, ferdig -> voiceViewModel.toggleShoppingItem(vare, ferdig) },
                    )
                }
                composable("chat") {
                    LaunchedEffect(Unit) { voiceViewModel.refreshBrain() }
                    ChatScreen(
                        state = voiceState,
                        onBack = { navController.popBackStack() },
                        onTalk = { navController.navigate("voice") { launchSingleTop = true } },
                        onSend = { tekst -> voiceViewModel.sendChat(tekst) },
                        onReadAloud = { tekst -> voiceViewModel.readAloud(tekst) },
                        onClear = { voiceViewModel.clearChat() },
                        onToggleSpeak = { voiceViewModel.setAutoSpeak(!voiceState.autoSpeak) },
                    )
                }
                composable("settings") {
                    SettingsScreen(
                        settings = settings,
                        voiceState = voiceState,
                        haptics = haptics,
                        onToggleHaptics = {},
                        onLogin = { navn, pin -> voiceViewModel.login(navn, pin) },
                        onDismissLoginError = { voiceViewModel.clearLoginError() },
                        onPair = { raw -> voiceViewModel.pairFromQr(raw) },
                        onPairManual = { host, port, code ->
                            voiceViewModel.pairManual(host, port, code)
                        },
                        onSetServerUrl = { url -> voiceViewModel.setServerUrl(url) },
                        onSetAutoSpeak = { v -> voiceViewModel.setAutoSpeak(v) },
                    )
                }
                composable("voice") {
                    VoiceScreen(
                        viewModel = voiceViewModel,
                        settings = settings,
                        haptics = haptics,
                        onClose = { navController.popBackStack() },
                        onChat = {
                            navController.navigate("chat") {
                                popUpTo(navController.graph.findStartDestination().id)
                                launchSingleTop = true
                            }
                        },
                    )
                }
            }
        }
        if (showNavBar) {
            NimayNavBar(
                items = navItems,
                currentRoute = route,
                onSelect = { target ->
                    navController.navigate(target) {
                        popUpTo(navController.graph.findStartDestination().id) {
                            saveState = true
                        }
                        launchSingleTop = true
                        restoreState = true
                    }
                },
            )
        }
    }
}
