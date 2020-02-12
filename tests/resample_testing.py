
from omegalpes.general.utils import resample_data
import random

total = 240

input_list = list(range(1, 240, 1))
dt_origin = 1.
dt_final = 1./2.

# for i in range(total):
#     input_list.append(random.random())

output_list = resample_data(input_list, dt_origin, dt_final)

print(output_list)