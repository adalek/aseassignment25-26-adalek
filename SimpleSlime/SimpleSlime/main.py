from Population import Population
from SIM import SIM


def main():
    agents = Population(10)
    sim = SIM(513, 513)
    agents.update(10000,sim)

    sim.save_image("slime.png")
    sim.sim_trails.save("slime_trails.png")


if __name__ == "__main__":
    main()
