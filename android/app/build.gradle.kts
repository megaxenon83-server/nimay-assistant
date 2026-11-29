import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// Release-signering. Nokkelen ligger utenfor repoet:
//   %USERPROFILE%\.nimay\keystore.properties  (lokal maskin)
//   NIMAY_KEYSTORE_* miljovariabler             (CI)
// Samme nokkel ma brukes for ALLE framtidige versjoner, ellers kan ikke
// brukerne oppdatere appen - de ma avinstallere og miste data.
val keystoreProps = Properties().apply {
    val local = File(System.getProperty("user.home"), ".nimay/keystore.properties")
    if (local.exists()) local.inputStream().use { load(it) }
    fun env(name: String, fallback: String?): String? =
        System.getenv(name) ?: fallback
    env("NIMAY_KEYSTORE_FILE", getProperty("storeFile"))?.let { setProperty("storeFile", it) }
    env("NIMAY_KEYSTORE_PASSWORD", getProperty("storePassword"))?.let { setProperty("storePassword", it) }
    env("NIMAY_KEY_ALIAS", getProperty("keyAlias"))?.let { setProperty("keyAlias", it) }
    env("NIMAY_KEY_PASSWORD", getProperty("keyPassword"))?.let { setProperty("keyPassword", it) }
}
val hasSigning = keystoreProps.getProperty("storeFile") != null &&
        keystoreProps.getProperty("storePassword") != null

android {
    namespace = "no.nimay.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "no.nimay.app"
        minSdk = 31
        targetSdk = 35
        versionCode = 13
        versionName = "0.7.0"
        // Voice Studio kjorer pa vertsmaskinen; 10.0.2.2 er verten fra emulatoren.
        buildConfigField("String", "NIMAY_API_BASE", "\"http://10.0.2.2:8088\"")
    }

    signingConfigs {
        if (hasSigning) {
            create("release") {
                val file = keystoreProps.getProperty("storeFile")
                storeFile = if (File(file).isAbsolute) File(file) else File(System.getProperty("user.home"), ".nimay/$file")
                storePassword = keystoreProps.getProperty("storePassword")
                keyAlias = keystoreProps.getProperty("keyAlias")
                keyPassword = keystoreProps.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        debug {
            isMinifyEnabled = false
        }
        release {
            isMinifyEnabled = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            if (hasSigning) signingConfig = signingConfigs.getByName("release")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    packaging {
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.12.01")
    implementation(composeBom)

    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.7")
    implementation("androidx.navigation:navigation-compose:2.8.5")

    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")

    implementation("com.squareup.okhttp3:okhttp:4.12.0")

    // QR-paring: ZXing embedded (Apache-2.0, ingen Google Play-tjenester)
    implementation("com.journeyapps:zxing-android-embedded:4.3.0")
    implementation("com.google.zxing:core:3.5.3")
    implementation("androidx.security:security-crypto:1.1.0-alpha06")

    debugImplementation("androidx.compose.ui:ui-tooling")
}
