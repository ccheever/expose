pluginManagement {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories { google(); mavenCentral() }
}
rootProject.name = "expose-exact2-apps"
// `bench` is the Android list benchmark's shared driver, unchanged (see README).
include(":bench", ":listbench", ":heavybench")
