set -eu
# Run from the Studio root with a read-only packaged SDK and separate fresh scratch.
sdk=$(realpath "$1")
work=$(realpath "$2")
mkdir "$work"
cp -r LICENSE NOTICE build.sh plugin "$work"
mkdir "$work/home" "$work/tmp"
bwrap --unshare-net --die-with-parent --ro-bind /usr /usr --ro-bind /etc /etc --ro-bind /bin /bin --ro-bind /lib /lib --ro-bind /lib64 /lib64 --proc /proc --dev /dev --ro-bind "$sdk" /sdk --bind "$work" /work --bind "$work/tmp" /tmp --chdir /work --clearenv --setenv HOME /work/home --setenv PATH /usr/bin:/bin --setenv LC_ALL C.UTF-8 bash build.sh /sdk
for api in opengl vulkan; do
  log="$work/$api.log"
  HOME="$work/home" SDL_AUDIODRIVER=dummy XDG_CONFIG_HOME="$work/conf" XDG_DATA_HOME="$work/data" XDG_CACHE_HOME="$work/cache" JUDAS_GRAPHICS="$api" JUDAS_EDITOR_PLUGIN="$work/out/ai-studio/plugin.so" JUDAS_EDITOR_AUTOTEST="$work/$api" JUDAS_EDITOR_AUTOTEST_PLUGIN=drop JUDAS_EDITOR_AUTOTEST_PLAY_CYCLES=1 timeout 100 "$sdk/judas_editor" "$sdk/projects/ai_workshop/AI_Workshop.judasproj" >"$log" 2>&1
  grep 'supported drop result: PASS' "$log"
done
