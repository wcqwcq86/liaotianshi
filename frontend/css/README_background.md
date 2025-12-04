# 聊天室背景颜色修改指南

本指南将说明如何修改聊天室的背景颜色，包括默认背景和各种天气条件下的背景。

## 背景颜色设置原理

聊天室背景颜色通过CSS类动态切换，这些类在`style.css`文件中定义。当前支持以下几种背景类型：

1. 默认背景 (`weather-bg-normal`)
2. 晴天背景 (`weather-bg-clear`)
3. 多云背景 (`weather-bg-cloudy`)
4. 阴天背景 (`weather-bg-overcast`)
5. 雨天背景 (`weather-bg-rainy`)
6. 雪天背景 (`weather-bg-snowy`)
7. 雾天背景 (`weather-bg-foggy`)
8. 雷暴背景 (`weather-bg-thunderstorm`)

## 修改背景颜色

要修改背景颜色，需要编辑`frontend/css/style.css`文件中的相应CSS类。

### 1. 修改默认背景颜色

默认背景颜色在`weather-bg-normal`类中定义：

```css
.weather-bg-normal {
    background: white;
    transition: all 0.5s ease;
}
```

您可以将`white`改为任何颜色值，例如：

```css
.weather-bg-normal {
    background: #f5f5f5; /* 浅灰色 */
    transition: all 0.5s ease;
}
```

### 2. 修改特定天气的背景颜色

以下是各种天气背景的默认设置：

```css
/* 晴天：橙色渐变 */
.weather-bg-clear {
    background: linear-gradient(135deg, #FFD700 0%, #FFA500 100%);
    transition: all 0.5s ease;
}

/* 多云：浅蓝色渐变 */
.weather-bg-cloudy {
    background: linear-gradient(135deg, #87CEEB 0%, #B0E0E6 100%);
    transition: all 0.5s ease;
}

/* 阴天：灰色背景 */
.weather-bg-overcast {
    background: linear-gradient(135deg, #808080 0%, #A9A9A9 100%);
    transition: all 0.5s ease;
}

/* 雨天：深蓝色渐变 */
.weather-bg-rainy {
    background: linear-gradient(135deg, #1E3A5F 0%, #191970 100%);
    transition: all 0.5s ease;
}

/* 雪天：浅蓝色渐变 */
.weather-bg-snowy {
    background: linear-gradient(135deg, #ECEFF1 0%, #CFD8DC 100%);
    transition: all 0.5s ease;
}

/* 雾天：浅灰色渐变 */
.weather-bg-foggy {
    background: linear-gradient(135deg, #F5F5F5 0%, #E0E0E0 100%);
    transition: all 0.5s ease;
}

/* 雷暴：深紫色渐变 */
.weather-bg-thunderstorm {
    background: linear-gradient(135deg, #2C1810 0%, #4B0082 100%);
    transition: all 0.5s ease;
}
```

### 3. 颜色值格式

您可以使用以下格式指定颜色：

- 十六进制颜色代码：`#FF0000`（红色）
- RGB颜色值：`rgb(255, 0, 0)`（红色）
- RGBA颜色值：`rgba(255, 0, 0, 0.5)`（半透明红色）
- 颜色名称：`red`（红色）
- 渐变效果：`linear-gradient(135deg, #FFD700 0%, #FFA500 100%)`（橙色渐变）

## 自定义背景示例

### 示例1：修改默认背景为浅蓝色

```css
.weather-bg-normal {
    background: #E6F3FF;
    transition: all 0.5s ease;
}
```

### 示例2：修改晴天背景为粉红色渐变

```css
.weather-bg-clear {
    background: linear-gradient(135deg, #FFB6C1 0%, #FF69B4 100%);
    transition: all 0.5s ease;
}
```

### 示例3：修改雨天背景为深绿色渐变

```css
.weather-bg-rainy {
    background: linear-gradient(135deg, #006400 0%, #228B22 100%);
    transition: all 0.5s ease;
}
```

## 生效方式

修改CSS文件后，刷新聊天室页面即可看到新的背景颜色效果。如果使用@天气功能，背景颜色会根据天气类型自动切换。

## 注意事项

1. 请确保修改后的背景颜色与文本颜色有足够的对比度，以保证良好的可读性。
2. 保留`transition: all 0.5s ease;`属性可以使背景切换更加平滑。
3. 如果修改了渐变效果，请确保渐变语法正确。

如果您需要进一步的帮助，请随时提问！