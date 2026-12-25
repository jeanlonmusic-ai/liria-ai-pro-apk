import glob
import os
from pythonforandroid.recipe import MesonRecipe


class LibthorvgRecipe(MesonRecipe):
    version = '0.13.6'
    url = 'https://github.com{version}.tar.gz'
    depends = ['png', 'libwebp', 'jpeg']
    built_libraries = {'libthorvg.so': 'src'}

    def get_recipe_meson_options(self, arch):
        options = super().get_recipe_meson_options(arch)
        options['binaries']['c_args'] = options['binaries'].get('c_args', [])
        options['binaries']['cpp_args'] = options['binaries'].get('cpp_args', [])

        ndk_dir = self.ctx.ndk_dir
        patterns = [
            os.path.join(ndk_dir, 'toolchains/llvm/prebuilt/*/lib/clang/*'),
            os.path.join(ndk_dir, 'toolchains/llvm/prebuilt/*/lib64/clang/*'),
        ]
        clang_dirs = []
        for pattern in patterns:
            clang_dirs.extend(glob.glob(pattern))

        if clang_dirs:
            clang_lib_dir = sorted(clang_dirs)[-1]
            options['binaries']['c_args'].append(f'-I{clang_lib_dir}/include')
            options['binaries']['cpp_args'].append(f'-I{clang_lib_dir}/include')

        options['project options']['engines'] = 'cpu,gl'
        options['project options']['loaders'] = 'svg,png,jpg,ttf,webp'
        options['project options']['extra'] = 'opengl_es,lottie_exp,openmp'
        options['project options']['bindings'] = 'capi'
        options['project options']['tools'] = 'all'
        return options


recipe = LibthorvgRecipe()
