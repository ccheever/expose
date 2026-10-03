plugins { id("com.android.application") }
android {
    namespace = "dev.exact.expose.listbench"
    compileSdk { version = release(37) { minorApiLevel = 2 } }
    defaultConfig {
        applicationId = "dev.exact.easybench.expose"
        minSdk = 31
        targetSdk = 36
        versionCode = 1
        versionName = "1"
        ndk { abiFilters += "arm64-v8a" }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = signingConfigs.getByName("debug")
        }
    }
    // The Rust library (../../apps/listbench/android, built by ../../apps/listbench/build-android.sh).
    sourceSets["main"].jniLibs.directories.add("build/rust/jniLibs")
    packaging { jniLibs { useLegacyPackaging = false } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
}
dependencies {
    implementation(project(":bench"))
}
