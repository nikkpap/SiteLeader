import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// Ίδια έκδοση με το SiteLeader.pyw: διαβάζεται το APP_VERSION από το desktop/SiteLeader.pyw
// (π.χ. 1.33.0 → versionName "1.33.0", versionCode 13300) – αλλάζεις μόνο ένα σημείο.
val appVersion: String = rootProject.file("../desktop/SiteLeader.pyw").takeIf { it.exists() }?.useLines { lines ->
    lines.firstNotNullOfOrNull { Regex("""^APP_VERSION\s*=\s*"([0-9.]+)"""").find(it)?.groupValues?.get(1) }
} ?: "0.0.0"
val appVersionCode: Int = appVersion.split(".").map { it.toIntOrNull() ?: 0 }.let { p ->
    p.getOrElse(0) { 0 } * 10000 + p.getOrElse(1) { 0 } * 100 + p.getOrElse(2) { 0 }
}

android {
    namespace = "gr.nikkpap.siteleader"
    compileSdk = 36

    defaultConfig {
        applicationId = "gr.nikkpap.siteleader"
        minSdk = 26
        targetSdk = 36
        versionCode = appVersionCode      // από το SiteLeader.pyw
        versionName = appVersion
    }

    // Υπογραφή: κλειδί από τα GitHub Secrets (SITELEADER_KEYSTORE…) → ίδια υπογραφή σε κάθε build, ώστε οι
    // ενημερώσεις OTA να εγκαθίστανται. Χωρίς κλειδί: debug υπογραφή (για νέα έκδοση ίσως χρειαστεί απεγκατάσταση).
    // Το κλειδί φτιάχνεται ΜΙΑ φορά με το android/signing/SiteLeader_SignSetup.bat
    val ksFile = System.getenv("SITELEADER_KEYSTORE")?.let { file(it) }?.takeIf { it.exists() }
    signingConfigs {
        if (ksFile != null) {
            create("release") {
                storeFile = ksFile
                storePassword = System.getenv("SITELEADER_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("SITELEADER_KEY_ALIAS") ?: "siteleader"
                keyPassword = System.getenv("SITELEADER_KEY_PASSWORD") ?: System.getenv("SITELEADER_KEYSTORE_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = if (ksFile != null) signingConfigs.getByName("release") else signingConfigs.getByName("debug")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    lint {
        abortOnError = false
        checkReleaseBuilds = false
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2025.06.00")
    implementation(composeBom)
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    debugImplementation("androidx.compose.ui:ui-tooling")

    implementation("androidx.core:core-ktx:1.16.0")
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.fragment:fragment-ktx:1.8.8")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.9.1")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.9.1")
    implementation("androidx.work:work-runtime-ktx:2.10.2")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
    // σκανάρισμα QR χωρίς άδεια κάμερας (Google Play services)
    implementation("com.google.android.gms:play-services-code-scanner:16.1.0")
}
