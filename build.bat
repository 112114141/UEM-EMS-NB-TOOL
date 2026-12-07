@echo off
chcp 65001 >nul
echo ========================================
echo   NB-TOOL - 打包脚本
echo ========================================
echo.
echo 正在安装依赖...
pip install requests pyinstaller -q
echo.
echo 正在打包...
pyinstaller --onefile --windowed --name "NB-TOOL" main.py
echo.
if exist "dist\NB-TOOL.exe" (
    echo ========================================
    echo   打包成功！
    echo   exe 文件位于: dist\NB-TOOL.exe
    echo ========================================
) else (
    echo 打包失败，请检查错误信息
)
echo.
pause