# imports
import numpy 
from PIL import Image, ImageDraw, ImageFont
import pandas
import random
from PyAstronomy import pyasl
from scipy.ndimage import gaussian_filter
import os
from pathlib import Path
import sys
b = pyasl.BallesterosBV_T()

#makes output dir
Path("wallpaper").mkdir(parents=True, exist_ok=True)


# sets global vars to change if you would like
width = 1920
height = 1080
font_size = 16

# math based on https://tannerhelland.com/2012/09/18/convert-temperature-rgb-algorithm-code.html
def convert_K_to_RGB(colour_temperature: float) -> numpy.ndarray:
    """
    Converts from K to RGB, algorithm courtesy of
    http://www.tannerhelland.com/4435/convert-temperature-rgb-algorithm-code/
    """
    # Range check.
    temp = numpy.asarray(colour_temperature, dtype=float)
    temp = numpy.clip(temp, 1000.0, 40000.0)
    tmp_internal = temp / 100.0

    # Red.
    red = numpy.where(
        tmp_internal <= 66.0,
        255.0,
        329.698727446 * numpy.power(numpy.maximum(tmp_internal - 60.0, 1e-6), -0.1332047592)
    )
    # Green.
    green = numpy.where(
        tmp_internal <= 66.0,
        99.4708025861 * numpy.log(tmp_internal) - 161.1195681661,
        288.1221695283 * numpy.power(numpy.maximum(tmp_internal - 60.0, 1e-6), -0.0755148492)
    )
    # Blue.
    blue = numpy.where(
        tmp_internal >= 66.0,
        255.0,
        numpy.where(
            tmp_internal <= 19.0,
            0.0,
            138.5177312231 * numpy.log(numpy.maximum(tmp_internal - 10.0, 1e-6)) - 305.0447927307
        )
    )

    rgb = numpy.stack([red, green, blue], axis=-1)
    return numpy.nan_to_num(numpy.clip(rgb, 0.0, 255.0), nan=255.0)

#load star dataset
csv_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "hygdata_v42.csv"
ds = pandas.read_csv(csv_path)

if os.path.exists('cache.npz'):
    data = numpy.load('cache.npz', allow_pickle=True)
    xyz = data["xyz"]
    lum = data["lum"]
    star_index = data["star_index"]
    li_rgb = data["li_rgb"]
else:
    #gets xyz from the dataset
    xyz = ds[["x", "y", "z"]].to_numpy(dtype=numpy.float64)

    #makes star lum for compatibility with the much larger athyg_40.csv if one wishes 
    lum = numpy.nan_to_num(10.0 ** ((4.85 - ds["absmag"].to_numpy(dtype=numpy.float64)) / 2.5), nan=1.0)

    # loads color index
    ci = ds["ci"].to_numpy(dtype=numpy.float64)

    # set star index 
    star_index = ds[["id"]].to_numpy(dtype=numpy.int32)

    # converts color into rgb 
    ci_k = b.bv2T(ci)
    ci_rgb = convert_K_to_RGB(ci_k)

    # converts color into 0-1 space
    li_rgb = (ci_rgb / 255.0) ** 2.2
    #saves to cache
    numpy.savez(
        'cache.npz',
        xyz=xyz,
        lum=lum,
        star_index=star_index,
        li_rgb=li_rgb,

    )



# sets canvas parameters aka 1080p or what ever the res is set to blank pixels using 32 bit float for each pixel 
canvas = numpy.zeros((height - 1, width - 1, 3), dtype=numpy.float32)

#adds a background gradient
back_ground_y = numpy.linspace(4, 12, height - 1, dtype=numpy.float32)[:, None, None]
back_ground_x = numpy.linspace(2, 8, width - 1, dtype=numpy.float32)[None, :, None]
canvas[:, :, 0] = back_ground_x[:, :, 0] * 0.2
canvas[:, :, 1] = back_ground_y[:, :, 0] * 0.6
canvas[:, :, 2] = back_ground_y[:, :, 0] * 1.2

# loops through stars to perfer stars with names 
i = 1 
while i < 20:
    star = random.randint(1,len(star_index - 1))
    if str(ds["proper"][star]) != "nan":
        break
    else:
        i = i + 1
        # print stars it tries for testing 
#        print("temp" + str(star))

# prints stars for debugging any edge cases in the dataset 
#print(star)
#sets star to a index vaule for fun to test with always same outcome 
# 0 is sol would point at earth
# Betelgeuse is 27919
# Sirius is 32263
# Vega is 90979
# proxima Centauri is 70666
#star = 27919

# gets the star cords from the star 
star_cords = xyz[star]

# get cords of every other star 
other_xyz = numpy.delete(xyz, star, axis=0)
li_rgb_other = numpy.delete(li_rgb, star, axis=0)
lum_1 = numpy.delete(lum, star, axis=0)
#gets the 3d camera angles pointing at sol system 
forward = -star_cords / numpy.linalg.norm(-star_cords)

# uses z as up per normal astronomy 
world_up = numpy.array([0.0, 0.0, 1.0])

#should probably have some check here but that edge case shouldnt happen 
right = numpy.cross(forward, world_up)
right /= numpy.linalg.norm(right)
up = numpy.cross(right, forward)

#shifts so that the camera is now 0,0,0
rel = other_xyz - star_cords

# mesuring along the cameras axis
xc = rel @ right
yc = rel @ up
zc = rel @ forward

#strips out stars that are not in front of the camera 
front = zc > 0.00001
xc = xc[front]
yc = yc[front]
zc = zc[front]
li_rgb_c = li_rgb_other[front]
lum_2 = lum_1[front]

# projects onto a 2d plane with a fov of 70 because i choose 70 fov 
f = 1.0 / numpy.tan(numpy.deg2rad(70 * 0.5))
u = f * (xc / zc)
v = f * (yc / zc)
px = width * 0.5 + u * (height * 0.5)
py = height * 0.5 - v * (height * 0.5)

# lables what in bounds is 
in_bounds = (px > 0) & (px < width - 1) & (py > 0) & (py < height - 1)

# strips out stars outside of the image
ix = numpy.round(px[in_bounds]).astype(numpy.int32)
iy = numpy.round(py[in_bounds]).astype(numpy.int32)
zc = zc[in_bounds]
li_rgb_in = li_rgb_c[in_bounds]
lum_3 = lum_2[in_bounds]

# uses lum to get intensity
intensity = (lum_3 / (zc * zc)) * 5000
intensity = numpy.column_stack([intensity] * 3)

# adds colors together so that when stars overlap the colors are added not overwritten
buffer = numpy.zeros((height, width, 3), dtype=numpy.float64)
numpy.add.at(buffer, (iy, ix), li_rgb_in * intensity)

# chooses star over 1.0 so that only bright ones glow 
glare_stars = numpy.maximum(0.0, buffer - 2.5)

#uses gaussian_filter to get glow
t_glow = gaussian_filter(glare_stars, sigma=(1.2, 1.2, 0))
w_glow  = gaussian_filter(glare_stars, sigma=(4.0, 4.0, 0))

# adds the glare into the buffer
buffer += (t_glow * 0.25) + (w_glow * 0.1)

# tone maps it back to 0-1 space 
rgb_mapped = buffer / (1.0 + buffer)

# uses lumianced based Reinhard instead of the normal Reinhard to provent too much color washing
lum_4 = 0.2126 * buffer[..., 0] + 0.7152 * buffer[..., 1] + 0.0722 * buffer[..., 2]
lum_mapped = numpy.clip(buffer / (1.0 + lum_4[..., None]), 0.0, 1.0)

# blending colors
mapped = (0.7 * lum_mapped) + ((1.0 - 0.6) * rgb_mapped)

# converts to rgb space
rgb_uncliped = (mapped ** (1.0 / 2.2)) * 255.0

# clips rgb 
canvas = numpy.clip(rgb_uncliped, 0 , 255).astype(numpy.uint8)

# turns the canvas into a object from the canvas with rgb 
output = Image.fromarray(canvas)

#set font to whatever it wants idrc what font 
font = ImageFont.load_default(size=font_size)

# adds checks for text that will be printed onto the image 
if ds["dist"][star] >= 100000:
    distance_v = ""
else:
    distance_v = " | Distance: " + str(numpy.round((ds["dist"][star]*3.262),1)) + " LY"
if str(ds["proper"][star]) == "nan":
    name = ""
else: 
    name = " | Name: " + str(ds["proper"][star])
if str(ds["spect"][star]) == "nan":
    spect = ""
else: 
    spect = " | Spectral Type: " + str(ds["spect"][star])
if str(ds["hip"][star]) == "nan":
    id_star = "ID: " + str(star)
else: 
    id_star = "Hip Id: " + str(ds["hip"][star])

#sets text to be printed onto the image 
text = id_star + distance_v + name + spect + " | Stars in photo: " + str(len(iy))

#draws text onto the image
draw = ImageDraw.Draw(output, mode="RGB")
draw.text((20, height-font_size-20), text, fill=(255,255,255,255), font=font)

#saves the image as a file on the disk based off the star
output.save("./wallpaper/HYG_star_" + str(star) + ".png")
