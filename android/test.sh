# Runs inside the emulator step: the tests, then pictures of the real screens.
set -ex
app=app.levelup.steps
gradle --no-daemon assembleDebug assembleDebugAndroidTest
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
adb shell pm grant $app android.permission.health.READ_STEPS
adb shell pm grant $app android.permission.health.WRITE_STEPS
adb shell pm grant $app android.permission.health.READ_SLEEP
adb shell pm grant $app android.permission.health.WRITE_SLEEP
adb shell am instrument -w $app.test/androidx.test.runner.AndroidJUnitRunner | tee result.txt
grep -q "^OK" result.txt
mkdir -p screens
adb shell am start -W -a android.intent.action.VIEW -d "levelup://link?code=ABCD2345" $app
sleep 4
adb exec-out screencap -p > screens/link.png
adb shell am start -W -a android.intent.action.VIEW_PERMISSION_USAGE -c android.intent.category.HEALTH_PERMISSIONS
sleep 2
adb logcat -d -b crash | tail -20
test -z "$(adb logcat -d -b crash | grep $app)"
