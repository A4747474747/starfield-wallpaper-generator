# imports
import numpy 
from PIL import Image, ImageDraw, ImageFont
import pandas
import random
from PyAstronomy import pyasl
b = pyasl.BallesterosBV_T()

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
# uses the same blur for each star so it doesnt use a large amount of cpu doing the same math for each one 
def make_glow_sprite(radius: int = 9) -> numpy.ndarray:
    y, x = numpy.mgrid[-radius : radius + 1, -radius : radius + 1]
    dist = numpy.sqrt(x**2 + y**2) / radius
    sprite = numpy.clip(1.0 - dist, 0.0, 1.0) ** 2.4
    sprite[dist > 1.0] = 0.0
    return sprite.astype(numpy.float32)

#load star dataset and get xyz 
ds = pandas.read_csv("hygdata_v42-trimmed.csv")
xyz = ds[["x", "y", "z"]].to_numpy(dtype=numpy.float64)

#loads star lum
lum = ds["lum"].to_numpy(dtype=numpy.float64)

# loads color index
ci = ds["ci"].to_numpy(dtype=numpy.float64)

# set star index 
star_index = ds[["id"]].to_numpy(dtype=numpy.int32)

# loops through stars to perfer stars with names 
i = 1 
while i < 20:
    star = random.randint(1,len(star_index))
    if str(ds["proper"][star]) != "nan":
        break
    else:
        i = i + 1
        # print stars it tries for testing 
#        print("temp" + str(star))

# prints stars for debugging any edge cases in the dataset 
print(star)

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
ci_other = numpy.delete(ci, star, axis=0)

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
ci_c = ci_other[front]

# projects onto a 2d plane with a fov of 70 because i choose 70 fov 
f = 1.0 / numpy.tan(numpy.deg2rad(70 * 0.5))
u = f * (xc / zc)
v = f * (yc / zc)
px = width * 0.5 + u * (height * 0.5)
py = height * 0.5 - v * (height * 0.5)

# lables what in bounds is 
in_bounds = (px > 0) & (px < width -1) & (py > 0) & (py < height -1)

# strips out stars outside of the image
ix = numpy.round(px[in_bounds]).astype(numpy.int32)
iy = numpy.round(py[in_bounds]).astype(numpy.int32)
ci_in = ci_c[in_bounds]

# sets canvas parameters aka 1080p or what ever the res is set to blank pixels using 32 bit float for each pixel 
canvas = numpy.zeros((height, width, 3), dtype=numpy.float32)

# converts color into rgb 
ci_k = b.bv2T(ci_in)
ci_rgb = convert_K_to_RGB(ci_k)

#turns stars into dots on the canvas
canvas[iy, ix] = ci_rgb

# turns the canvas into a object from the canvas with rgb 
output = Image.fromarray(numpy.clip(canvas, 0, 255).astype(numpy.uint8), mode="RGB")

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

#sets text to be printed onto the image 
text = "ID: " + str(star) + distance_v + name + spect + " | Stars in photo: " + str(len(iy))

#draws text onto the image
draw = ImageDraw.Draw(output, mode="RGB")
draw.text((20, height-font_size-20), text, fill=(255,255,255,255), font=font)

#saves the image as a file on the disk based off the star
output.save("./wallpaper/HYG_star_" + str(star) + ".png")
